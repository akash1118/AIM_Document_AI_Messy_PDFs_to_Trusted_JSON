"""Module 4 (Video 7): Calibrated confidence scoring and risk-tiered human review queues."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .schemas import DocumentResult, EvidencedField

AUTO_ACCEPT_THRESHOLD = 0.85
SECONDS_PER_REVIEWED_FIELD = 18.0
BASE_REJECT_REVIEW_SECONDS = 45.0


def score_field_confidence(field_obj: EvidencedField[Any], require_evidence: bool = True) -> float:
    """Compute calibrated confidence combining OCR score, citation match, and rule issues.

    Deliberately penalizes missing/unverified evidence and validation failures rather than
    trusting a model's raw self-reported score.
    """
    if field_obj.value is None:
        return 0.0
    score = max(0.0, min(1.0, field_obj.ocr_confidence))
    if require_evidence:
        if field_obj.evidence is None or not field_obj.evidence.verified:
            score *= 0.45
        else:
            score *= (0.75 + 0.25 * (field_obj.evidence.match_score / 100.0))

    hard_fail = any(
        i.startswith(("format:", "arithmetic:", "cross_doc:", "unverified_citation", "invalid_page_number", "missing_page_evidence"))
        for i in field_obj.issues
    )
    if hard_fail:
        score = min(score, 0.55)
    return round(max(0.0, min(1.0, score)), 4)


def assign_review_status(
    result: DocumentResult,
    threshold: float = AUTO_ACCEPT_THRESHOLD,
    require_evidence: bool = True,
    review_enabled: bool = True,
    emit: Optional[Callable[..., None]] = None,
) -> List[Dict[str, Any]]:
    """Assign field & doc statuses and return queue items for human reviewers."""
    if result.outcome == "rejected":
        result.review_seconds = BASE_REJECT_REVIEW_SECONDS
        item = {
            "doc_id": result.doc_id,
            "doc_type": result.doc_type,
            "priority": "high",
            "reason": result.rejection_reason or "document_rejected",
            "fields": [],
            "estimated_review_seconds": result.review_seconds,
        }
        if emit:
            emit("routed_to_review", doc_id=result.doc_id, priority="high", reason=item["reason"])
        return [item]

    flagged_fields: List[str] = []
    confs: List[float] = []
    for name, fobj in result.fields.items():
        if fobj.value is None:
            fobj.status = "missing"
            fobj.confidence = 0.0
            flagged_fields.append(name)
            continue
        c = score_field_confidence(fobj, require_evidence=require_evidence)
        fobj.confidence = c
        confs.append(c)
        if review_enabled and (c < threshold or fobj.issues):
            fobj.status = "needs_review"
            flagged_fields.append(name)
        else:
            fobj.status = "accepted"

    result.document_confidence = round(min(confs) if confs else 0.0, 4)

    if review_enabled and (flagged_fields or result.validation_issues):
        result.outcome = "needs_review"
        # Realistic human verification time: review flagged fields plus short doc context check
        result.review_seconds = round(10.0 + len(flagged_fields) * SECONDS_PER_REVIEWED_FIELD, 2)
        priority = "high" if any("arithmetic" in i or "unverified_citation" in i for i in result.validation_issues) or len(flagged_fields) >= 3 else "medium"
        item = {
            "doc_id": result.doc_id,
            "doc_type": result.doc_type,
            "priority": priority,
            "reason": ", ".join(result.validation_issues[:3]) if result.validation_issues else "low_confidence_fields",
            "fields": flagged_fields,
            "estimated_review_seconds": result.review_seconds,
        }
        if emit:
            emit("routed_to_review", doc_id=result.doc_id, priority=priority, flagged_count=len(flagged_fields), review_seconds=result.review_seconds)
        return [item]

    result.outcome = "accepted"
    result.review_seconds = 0.0
    return []


def write_review_queue(path: Path, items: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for item in items:
            fh.write(json.dumps(item, ensure_ascii=False) + "\n")
