"""Module 1 (Video 1): Reproduce and diagnose the 7 PDF failure modes with naive extraction."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List

import pymupdf  # PyMuPDF

from .dataset import ROOT, load_manifest
from .multilingual import detect_script


def garble_score(text: str) -> float:
    """Estimate broken CMap / mojibake likelihood via abnormal keyword absence & shifted digits."""
    if not text.strip():
        return 0.0
    hits = 0
    lowered = text.lower()
    expected_tokens = ("account", "invoice", "gstin", "salary", "claim", "balance", "total", "pan", "ifsc")
    if any(tok in lowered for tok in expected_tokens):
        return 0.0
    shifted_markers = ("dffrxqw", "lqyrflh", "vdodub", "fodlp", "edodqfh", "wrwdo", "lvjf", "sdq")
    hits = sum(1 for tok in shifted_markers if tok in lowered)
    return min(1.0, hits / 2.0) if hits else 0.55


def inspect_pdf_naive(pdf_path: Path) -> List[Dict[str, Any]]:
    """Run naive PyMuPDF text extraction page by page and diagnose likely failure modes."""
    doc = pymupdf.open(str(pdf_path))
    findings: List[Dict[str, Any]] = []
    for p_no, page in enumerate(doc, start=1):
        text = page.get_text("text") or ""
        images = page.get_images(full=True)
        chars = len(text.strip())
        g_score = garble_score(text)
        script = detect_script(text)

        detected: List[str] = []
        if chars < 30 and images:
            detected.append("F1_scanned_image_only")
        if chars >= 30 and g_score >= 0.5:
            detected.append("F2_broken_unicode_cmap")
        blocks = [b for b in page.get_text("blocks") if len(b) >= 5 and str(b[4]).strip()]
        has_left = any(b[0] < 120 for b in blocks)
        has_right = any(b[0] >= 280 for b in blocks)
        if has_left and has_right:
            detected.append("F3_multi_column_reading_order")
        if "DATE" in text and "BALANCE" in text and not page.get_drawings():
            detected.append("F4_borderless_or_split_table")
        if images and chars < 30:
            detected.append("F5_check_skew_or_low_dpi")
        if script in ("hi", "hi+en", "bn", "bn+en", "mixed"):
            detected.append("F6_bilingual_indic_font")
        if "DRAFT / STAMPED" in text or "STAMPED" in text:
            detected.append("F7_merged_header_or_stamp_noise")

        findings.append({
            "page": p_no,
            "naive_chars": chars,
            "images": len(images),
            "script": script,
            "garble_score": round(g_score, 2),
            "detected_modes": detected,
            "preview": text.strip().replace("\n", " | ")[:160],
        })
    doc.close()
    return findings


def main() -> None:
    parser = argparse.ArgumentParser(description="Diagnose the 7 PDF failure modes with naive extraction.")
    parser.add_argument("doc_id", nargs="*", help="Document ID(s) like DOC-03 DOC-07, or omit to scan samples.")
    args = parser.parse_args()

    manifest = load_manifest()
    by_id = {d["doc_id"]: d for d in manifest["documents"]}
    targets = args.doc_id if args.doc_id else ["DOC-01", "DOC-03", "DOC-04", "DOC-05", "DOC-06", "DOC-07", "DOC-08", "DOC-09"]

    report = []
    for did in targets:
        meta = by_id[did]
        pages = inspect_pdf_naive(ROOT / meta["pdf_relpath"])
        report.append({
            "doc_id": did,
            "doc_type": meta["doc_type"],
            "expected_tags": meta["failure_tags"],
            "pages": pages,
        })
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
