"""Module 2 (Video 2): Page-by-page profiler and cheapest-reliable-engine router."""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import pymupdf  # PyMuPDF

from .dataset import ROOT, load_manifest, load_saved_output
from .failures import garble_score
from .multilingual import detect_script

ENGINE_COST_USD_PER_PAGE = {
    "pymupdf_text": 0.0001,
    "pdfplumber_layout": 0.0005,
    "tesseract_ocr": 0.0012,
    "rapidocr": 0.0015,
    "docling": 0.0025,
    "vlm_or_hosted": 0.0120,
}


class SpendCapExceeded(RuntimeError):
    """Raised before calling a hosted document model that would exceed DOCAI_SPEND_CAP_USD."""


def load_env(env_path: Optional[Path] = None) -> None:
    """Load simple KEY=VALUE lines from .env without overriding existing shell variables."""
    path = env_path or (ROOT / ".env")
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        os.environ.setdefault(key.strip(), val.strip())


def engine_availability() -> Dict[str, Any]:
    """Report which optional parsers/OCR engines are installed in this environment."""
    return {
        "pymupdf": True,
        "pdfplumber": importlib.util.find_spec("pdfplumber") is not None,
        "docling": importlib.util.find_spec("docling") is not None,
        "rapidocr": importlib.util.find_spec("rapidocr_onnxruntime") is not None,
        "pytesseract": importlib.util.find_spec("pytesseract") is not None,
        "tesseract_binary": shutil.which("tesseract") is not None,
        "rapidfuzz": importlib.util.find_spec("rapidfuzz") is not None,
    }


@dataclass
class SpendTracker:
    cap_usd: float = 1.00
    spent_usd: float = 0.0

    def reserve(self, amount_usd: float, emit: Optional[Callable[..., None]] = None) -> None:
        if self.spent_usd + amount_usd > self.cap_usd:
            if emit:
                emit("spend_cap_blocked", spent=round(self.spent_usd, 4), requested=round(amount_usd, 4), cap=self.cap_usd)
            raise SpendCapExceeded(
                f"Hosted model call (${amount_usd:.4f}) would exceed spend cap ${self.cap_usd:.2f} (spent ${self.spent_usd:.4f})."
            )
        self.spent_usd += amount_usd


@dataclass
class PageResult:
    page: int
    engine: str
    reason: str
    script: str
    text: str
    cost_usd: float
    ms: float
    used_saved_output: bool
    warnings: List[str] = field(default_factory=list)


def profile_page(page: pymupdf.Page) -> Dict[str, Any]:
    """Inspect a single PDF page to pick the cheapest reliable extraction engine."""
    text = page.get_text("text") or ""
    chars = len(text.strip())
    images = page.get_images(full=True)
    g_score = garble_score(text)
    script = detect_script(text)
    blocks = [b for b in page.get_text("blocks") if len(b) >= 5 and str(b[4]).strip()]
    two_col = any(b[0] >= 280 for b in blocks) and any(b[0] < 120 for b in blocks)
    table_hint = ("DATE" in text and "BALANCE" in text) or ("QTY" in text and "RATE" in text)
    stamp_hint = "STAMPED" in text
    return {
        "chars": chars,
        "images": len(images),
        "garble_score": round(g_score, 2),
        "script": script,
        "two_col": two_col,
        "table_hint": table_hint,
        "stamp_hint": stamp_hint,
    }


def route_page(profile: Dict[str, Any], allow_vlm: bool = True) -> tuple[str, str]:
    """Choose the cheapest reliable engine for one page based on its profile."""
    if profile["chars"] < 30 and profile["images"] > 0:
        if allow_vlm:
            return "vlm_or_hosted", "image_only_scan_needs_ocr_or_vlm"
        return "tesseract_ocr", "image_only_scan_cpu_ocr_fallback"
    if profile["garble_score"] >= 0.5:
        if allow_vlm:
            return "vlm_or_hosted", "broken_unicode_cmap_requires_visual_read"
        return "tesseract_ocr", "broken_unicode_cmap_cpu_ocr_fallback"
    if profile["script"] in ("bn", "bn+en", "hi", "hi+en", "mixed"):
        return ("vlm_or_hosted" if allow_vlm else "tesseract_ocr"), f"bilingual_{profile['script']}_script"
    if profile["table_hint"] or profile["two_col"] or profile["stamp_hint"]:
        return "pdfplumber_layout", "structured_table_or_multi_column_layout"
    return "pymupdf_text", "clean_digital_text_page"


def _extract_two_col_pymupdf(page: pymupdf.Page) -> str:
    """Sort blocks by column (left then right) then top-to-bottom to fix F3 reading order."""
    blocks = [b for b in page.get_text("blocks") if len(b) >= 5 and str(b[4]).strip()]
    mid_x = page.rect.width / 2.0
    left = sorted([b for b in blocks if b[0] < mid_x], key=lambda b: (round(b[1], 1), b[0]))
    right = sorted([b for b in blocks if b[0] >= mid_x], key=lambda b: (round(b[1], 1), b[0]))
    return "\n".join(str(b[4]).strip() for b in left + right)


def extract_document_pages(
    pdf_path: Path,
    doc_id: str,
    allow_vlm: bool = True,
    naive: bool = False,
    spend: Optional[SpendTracker] = None,
    emit: Optional[Callable[..., None]] = None,
) -> List[PageResult]:
    """Extract text page by page using either naive PyMuPDF or cost-aware routing."""
    doc = pymupdf.open(str(pdf_path))
    saved_cache: Optional[Dict[str, Any]] = None
    results: List[PageResult] = []
    avail = engine_availability()

    for p_no, page in enumerate(doc, start=1):
        t0 = time.perf_counter()
        if naive:
            text = page.get_text("text") or ""
            ms = round((time.perf_counter() - t0) * 1000, 2)
            results.append(PageResult(
                page=p_no,
                engine="pymupdf_text",
                reason="naive_single_engine_baseline",
                script=detect_script(text),
                text=text,
                cost_usd=ENGINE_COST_USD_PER_PAGE["pymupdf_text"],
                ms=ms,
                used_saved_output=False,
            ))
            continue

        prof = profile_page(page)
        engine, reason = route_page(prof, allow_vlm=allow_vlm)
        if emit:
            emit("engine_routed", doc_id=doc_id, page=p_no, engine=engine, reason=reason, script=prof["script"])

        warnings: List[str] = []
        used_saved = False
        cost = ENGINE_COST_USD_PER_PAGE[engine]

        if engine == "pymupdf_text":
            text = page.get_text("text") or ""
        elif engine == "pdfplumber_layout":
            if avail["pdfplumber"]:
                import pdfplumber  # type: ignore
                with pdfplumber.open(str(pdf_path)) as pp:
                    text = pp.pages[p_no - 1].extract_text(layout=True) or ""
            else:
                text = _extract_two_col_pymupdf(page) if prof["two_col"] else (page.get_text("text") or "")
                warnings.append("pdfplumber_not_installed_used_pymupdf_block_sort")
        elif engine in ("tesseract_ocr", "rapidocr"):
            # CPU-first fallback: use saved OCR output when Tesseract/RapidOCR binaries aren't installed.
            if saved_cache is None:
                saved_cache = load_saved_output(doc_id)
            page_map = {p["page"]: p["text"] for p in saved_cache["pages"]}
            text = page_map.get(p_no, "")
            used_saved = True
            warnings.append(f"{engine}_unavailable_used_saved_output")
        else:  # vlm_or_hosted
            if spend is not None:
                spend.reserve(cost, emit=emit)
            if saved_cache is None:
                saved_cache = load_saved_output(doc_id)
            page_map = {p["page"]: p["text"] for p in saved_cache["pages"]}
            text = page_map.get(p_no, "")
            used_saved = True
            warnings.append("offline_saved_vlm_replay")

        ms = round((time.perf_counter() - t0) * 1000, 2)
        if emit:
            emit("engine_call", doc_id=doc_id, page=p_no, engine=engine, cost_usd=cost, ms=ms, used_saved_output=used_saved)
        results.append(PageResult(
            page=p_no,
            engine=engine,
            reason=reason,
            script=prof["script"],
            text=text,
            cost_usd=cost,
            ms=ms,
            used_saved_output=used_saved,
            warnings=warnings,
        ))

    doc.close()
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Route each PDF page to the cheapest reliable engine.")
    parser.add_argument("doc_id", help="Document ID, e.g. DOC-03 or DOC-07")
    parser.add_argument("--cpu-only", action="store_true", help="Disable VLM routing (OCR-plus-rules path)")
    parser.add_argument("--spend-cap", type=float, default=1.0, help="Hard USD spend cap for hosted model calls")
    args = parser.parse_args()

    load_env()
    manifest = load_manifest()
    meta = {d["doc_id"]: d for d in manifest["documents"]}[args.doc_id]
    spend = SpendTracker(cap_usd=args.spend_cap)
    pages = extract_document_pages(ROOT / meta["pdf_relpath"], args.doc_id, allow_vlm=not args.cpu_only, spend=spend)
    print(json.dumps({
        "doc_id": args.doc_id,
        "availability": engine_availability(),
        "total_cost_usd": round(sum(p.cost_usd for p in pages), 4),
        "pages": [
            {
                "page": p.page,
                "engine": p.engine,
                "reason": p.reason,
                "script": p.script,
                "chars": len(p.text),
                "cost_usd": p.cost_usd,
                "used_saved_output": p.used_saved_output,
                "warnings": p.warnings,
            }
            for p in pages
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
