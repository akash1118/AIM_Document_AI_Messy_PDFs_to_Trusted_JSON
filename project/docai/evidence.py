"""Module 3 (Video 5): Every field needs a receipt — verify page evidence against source pages."""
from __future__ import annotations

import importlib.util
from difflib import SequenceMatcher
from typing import Any, Callable, Dict, List, Optional

from .multilingual import normalize_digits, normalize_unicode
from .schemas import EvidencedField

HAS_RAPIDFUZZ = importlib.util.find_spec("rapidfuzz") is not None


def fuzzy_partial_ratio(needle: str, haystack: str) -> float:
    """Return partial match score in [0, 100], preferring rapidfuzz when installed."""
    if not needle or not haystack:
        return 0.0
    if needle in haystack:
        return 100.0
    if HAS_RAPIDFUZZ:
        from rapidfuzz import fuzz  # type: ignore
        return float(fuzz.partial_ratio(needle, haystack))
    # Stdlib sliding-window fallback for minimal CPU installs
    n_len = len(needle)
    if n_len >= len(haystack):
        return round(SequenceMatcher(None, needle, haystack).ratio() * 100.0, 2)
    best = 0.0
    step = max(1, n_len // 4)
    for start in range(0, len(haystack) - n_len + 1, step):
        window = haystack[start:start + n_len]
        score = SequenceMatcher(None, needle, window).ratio() * 100.0
        if score > best:
            best = score
            if best >= 96.0:
                break
    return round(best, 2)


def verify_field_evidence(
    field_name: str,
    field_obj: EvidencedField[Any],
    page_texts: Dict[int, str],
    min_score: float = 88.0,
    emit: Optional[Callable[..., None]] = None,
    doc_id: str = "",
) -> EvidencedField[Any]:
    """Verify a single non-null field's quote exists on its cited 1-indexed page."""
    if field_obj.value is None:
        return field_obj

    ev = field_obj.evidence
    if ev is None:
        field_obj.issues.append("missing_page_evidence")
        if emit:
            emit("citation_rejected", doc_id=doc_id, field=field_name, reason="missing_page_evidence")
        return field_obj

    if ev.page not in page_texts:
        ev.verified = False
        ev.match_score = 0.0
        field_obj.issues.append(f"invalid_page_number:{ev.page}")
        if emit:
            emit("citation_rejected", doc_id=doc_id, field=field_name, page=ev.page, reason="invalid_page_number")
        return field_obj

    page_norm = normalize_digits(normalize_unicode(page_texts[ev.page])).lower()
    quote_norm = normalize_digits(normalize_unicode(ev.quote)).lower()
    score = fuzzy_partial_ratio(quote_norm, page_norm)
    ev.match_score = round(score, 2)
    ev.verified = score >= min_score

    if not ev.verified:
        field_obj.issues.append(f"unverified_citation:page={ev.page},score={score:.1f}")
        if emit:
            emit(
                "citation_rejected",
                doc_id=doc_id,
                field=field_name,
                page=ev.page,
                score=round(score, 1),
                reason="quote_not_found_on_cited_page",
            )
    return field_obj


def verify_document_evidence(
    fields: Dict[str, EvidencedField[Any]],
    page_texts: Dict[int, str],
    min_score: float = 88.0,
    emit: Optional[Callable[..., None]] = None,
    doc_id: str = "",
) -> float:
    """Verify every non-null field and return citation coverage in [0.0, 1.0]."""
    non_null = 0
    verified = 0
    for name, fobj in fields.items():
        if fobj.value is None:
            continue
        non_null += 1
        verify_field_evidence(name, fobj, page_texts, min_score=min_score, emit=emit, doc_id=doc_id)
        if fobj.evidence is not None and fobj.evidence.verified:
            verified += 1
    if non_null == 0:
        return 1.0
    return round(verified / non_null, 4)
