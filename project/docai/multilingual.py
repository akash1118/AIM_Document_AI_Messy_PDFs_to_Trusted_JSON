"""Module 5 (Video 8): Multilingual helpers, preprocessing, and per-language CER/WER."""
from __future__ import annotations

import re
import unicodedata
from typing import Dict, List, Tuple

from PIL import Image, ImageEnhance, ImageFilter

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
BENGALI_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

RE_DEVANAGARI = re.compile(r"[\u0900-\u097F]")
RE_BENGALI = re.compile(r"[\u0980-\u09FF]")
RE_LATIN = re.compile(r"[A-Za-z]")


def normalize_unicode(text: str) -> str:
    """Normalize text to NFC and collapse horizontal whitespace."""
    nfc = unicodedata.normalize("NFC", text or "")
    return re.sub(r"[ \t]+", " ", nfc).strip()


def normalize_digits(text: str) -> str:
    """Convert Devanagari (0-9) and Bengali (0-9) numerals to ASCII digits."""
    return (text or "").translate(DEVANAGARI_DIGITS).translate(BENGALI_DIGITS)


def detect_script(text: str) -> str:
    """Classify dominant script mix for page routing and per-language metrics."""
    s = text or ""
    n_hi = len(RE_DEVANAGARI.findall(s))
    n_bn = len(RE_BENGALI.findall(s))
    n_en = len(RE_LATIN.findall(s))
    if n_hi >= 3 and n_bn >= 3:
        return "mixed"
    if n_hi >= 3:
        return "hi+en" if n_en >= 5 else "hi"
    if n_bn >= 3:
        return "bn+en" if n_en >= 5 else "bn"
    return "en"


def script_counts(text: str) -> Dict[str, int]:
    """Return character counts by script family."""
    s = text or ""
    return {
        "latin": len(RE_LATIN.findall(s)),
        "devanagari": len(RE_DEVANAGARI.findall(s)),
        "bengali": len(RE_BENGALI.findall(s)),
    }


def preprocess_scan(image: Image.Image, target_min_width: int = 1200, deskew_deg: float = 0.0) -> Tuple[Image.Image, Dict[str, object]]:
    """CPU-only Pillow preprocessing for bad scans: grayscale, upscale, deskew, contrast."""
    actions: List[str] = []
    img = image.convert("L")
    actions.append("grayscale")

    if img.width < target_min_width:
        scale = min(2.5, target_min_width / max(1, img.width))
        new_size = (int(img.width * scale), int(img.height * scale))
        img = img.resize(new_size, Image.Resampling.LANCZOS)
        actions.append(f"upscale_{scale:.2f}x")

    if abs(deskew_deg) >= 0.5:
        img = img.rotate(-deskew_deg, expand=True, fillcolor=255)
        actions.append(f"deskew_{deskew_deg:+.1f}deg")

    img = ImageEnhance.Contrast(img).enhance(1.6)
    img = img.filter(ImageFilter.SHARPEN)
    actions.extend(["contrast_1.6", "sharpen"])
    return img, {"actions": actions, "width": img.width, "height": img.height}


def _levenshtein(seq_a, seq_b) -> int:
    """Memory-light Levenshtein edit distance for characters or tokens."""
    if seq_a == seq_b:
        return 0
    if not seq_a:
        return len(seq_b)
    if not seq_b:
        return len(seq_a)
    prev = list(range(len(seq_b) + 1))
    for i, item_a in enumerate(seq_a, start=1):
        curr = [i] + [0] * len(seq_b)
        for j, item_b in enumerate(seq_b, start=1):
            cost = 0 if item_a == item_b else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[-1]


def char_error_rate(reference: str, hypothesis: str) -> float:
    """Compute CER = edit_distance(chars) / max(1, len(ref_chars))."""
    ref = normalize_unicode(reference)
    hyp = normalize_unicode(hypothesis)
    if not ref:
        return 0.0 if not hyp else 1.0
    return round(_levenshtein(ref, hyp) / len(ref), 4)


def word_error_rate(reference: str, hypothesis: str) -> float:
    """Compute WER = edit_distance(words) / max(1, len(ref_words))."""
    ref_words = normalize_unicode(reference).split()
    hyp_words = normalize_unicode(hypothesis).split()
    if not ref_words:
        return 0.0 if not hyp_words else 1.0
    return round(_levenshtein(ref_words, hyp_words) / len(ref_words), 4)


def language_error_report(samples: List[Dict[str, str]]) -> Dict[str, Dict[str, float]]:
    """Aggregate CER and WER separately per language ('en', 'hi', 'bn', etc.)."""
    grouped: Dict[str, List[Tuple[str, str]]] = {}
    for row in samples:
        lang = row["language"]
        grouped.setdefault(lang, []).append((row["reference"], row["hypothesis"]))
    summary: Dict[str, Dict[str, float]] = {}
    for lang, pairs in sorted(grouped.items()):
        total_ref_chars = sum(max(1, len(normalize_unicode(r))) for r, _ in pairs)
        total_char_edits = sum(_levenshtein(normalize_unicode(r), normalize_unicode(h)) for r, h in pairs)
        total_ref_words = sum(max(1, len(normalize_unicode(r).split())) for r, _ in pairs)
        total_word_edits = sum(_levenshtein(normalize_unicode(r).split(), normalize_unicode(h).split()) for r, h in pairs)
        summary[lang] = {
            "samples": float(len(pairs)),
            "cer": round(total_char_edits / total_ref_chars, 4),
            "wer": round(total_word_edits / total_ref_words, 4),
        }
    return summary
