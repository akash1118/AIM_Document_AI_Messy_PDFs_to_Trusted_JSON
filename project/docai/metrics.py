"""Module 5 (Video 9): Field precision/recall, citation coverage, escape rate, and cost per page."""
from __future__ import annotations

import importlib.util
import re
from difflib import SequenceMatcher
from typing import Any, Dict, List, Tuple

from .multilingual import normalize_digits, normalize_unicode
from .schemas import DocumentResult

HAS_RAPIDFUZZ = importlib.util.find_spec("rapidfuzz") is not None

EXACT_FIELDS = {
    "account_number", "ifsc", "invoice_number", "gstin", "pan",
    "employee_id", "policy_number", "claim_id", "application_id",
    "statement_start", "statement_end", "invoice_date", "pay_period",
    "incident_date", "dob", "claim_type", "account_type",
    "kyc_verified", "consent_signed", "transaction_count",
}
NUMERIC_FIELDS = {
    "opening_balance", "total_credits", "total_debits", "closing_balance",
    "subtotal", "cgst", "sgst", "grand_total",
    "basic_pay", "hra", "allowances", "gross_pay",
    "pf_deduction", "tds_deduction", "total_deductions", "net_pay",
    "claimed_amount", "approved_amount",
}
FUZZY_NAME_FIELDS = {
    "account_holder", "vendor_name", "buyer_name",
    "employee_name", "employer_name", "claimant_name", "applicant_name",
}
HONORIFICS = re.compile(r"^(mr\.?|ms\.?|mrs\.?|shri|smt\.?)\s+", re.IGNORECASE)


def _norm_name(s: str) -> str:
    txt = normalize_unicode(str(s)).lower()
    txt = HONORIFICS.sub("", txt)
    txt = re.sub(r"[.,;:]+$", "", txt)
    return " ".join(sorted(txt.split()))


def _token_sort_ratio(a: str, b: str) -> float:
    na, nb = _norm_name(a), _norm_name(b)
    if na == nb:
        return 100.0
    if HAS_RAPIDFUZZ:
        from rapidfuzz import fuzz  # type: ignore
        return float(fuzz.token_sort_ratio(na, nb))
    return round(SequenceMatcher(None, na, nb).ratio() * 100.0, 2)


def fields_match(field_name: str, pred: Any, gold: Any) -> bool:
    """Apply frozen rules from data/matching_rules.md."""
    if pred is None or gold is None:
        return pred is None and gold is None
    if field_name in NUMERIC_FIELDS:
        try:
            return abs(float(pred) - float(gold)) <= 0.01
        except (TypeError, ValueError):
            return False
    if field_name == "transaction_count":
        try:
            return int(pred) == int(gold)
        except (TypeError, ValueError):
            return False
    if isinstance(gold, bool):
        return bool(pred) is gold
    if field_name in FUZZY_NAME_FIELDS:
        return _token_sort_ratio(str(pred), str(gold)) >= 90.0
    # Default / exact code or date
    p_norm = normalize_digits(str(pred)).strip().upper()
    g_norm = normalize_digits(str(gold)).strip().upper()
    return p_norm == g_norm


def compute_metrics(
    results: List[DocumentResult],
    gold_by_doc: Dict[str, Dict[str, Any]],
    reviewer_rate_usd: float = 18.0,
) -> Dict[str, Any]:
    """Compute overall, per-doc-type, and per-field metrics including review cost per page."""
    total_tp = total_fp = total_fn = 0
    per_doc_type: Dict[str, Dict[str, int]] = {}
    per_field: Dict[str, Dict[str, int]] = {}

    non_null_fields = 0
    verified_fields = 0
    auto_accepted_fields = 0
    auto_accepted_errors = 0
    reviewed_docs = 0
    rejected_docs = 0
    total_pages = 0
    total_engine_cost = 0.0
    total_review_seconds = 0.0
    mismatches: List[Dict[str, Any]] = []

    for res in results:
        total_pages += res.page_count
        total_engine_cost += res.engine_cost_usd
        total_review_seconds += res.review_seconds
        if res.outcome == "rejected":
            rejected_docs += 1
        elif res.outcome == "needs_review":
            reviewed_docs += 1

        gold = gold_by_doc[res.doc_id]
        dt_bucket = per_doc_type.setdefault(res.doc_type, {"tp": 0, "fp": 0, "fn": 0, "docs": 0})
        dt_bucket["docs"] += 1

        for key, gold_val in gold.items():
            if key in ("doc_type", "document_language"):
                continue
            f_bucket = per_field.setdefault(key, {"tp": 0, "fp": 0, "fn": 0})
            fobj = res.fields.get(key)
            pred_val = fobj.value if (fobj is not None and res.outcome != "rejected") else None

            if pred_val is not None:
                non_null_fields += 1
                if fobj is not None and fobj.evidence is not None and fobj.evidence.verified:
                    verified_fields += 1

            ok = fields_match(key, pred_val, gold_val)
            if ok and pred_val is not None:
                total_tp += 1
                dt_bucket["tp"] += 1
                f_bucket["tp"] += 1
            else:
                if pred_val is not None:
                    total_fp += 1
                    dt_bucket["fp"] += 1
                    f_bucket["fp"] += 1
                if gold_val is not None:
                    total_fn += 1
                    dt_bucket["fn"] += 1
                    f_bucket["fn"] += 1
                mismatches.append({
                    "doc_id": res.doc_id,
                    "doc_type": res.doc_type,
                    "field": key,
                    "gold": gold_val,
                    "pred": pred_val,
                    "doc_outcome": res.outcome,
                    "field_status": fobj.status if fobj else "missing",
                    "issues": fobj.issues if fobj else ["document_rejected"],
                })

            if fobj is not None and res.outcome == "accepted" and fobj.status == "accepted" and pred_val is not None:
                auto_accepted_fields += 1
                if not ok:
                    auto_accepted_errors += 1

    def _prf(b: Dict[str, int]) -> Dict[str, Any]:
        p = b["tp"] / (b["tp"] + b["fp"]) if (b["tp"] + b["fp"]) else 1.0
        r = b["tp"] / (b["tp"] + b["fn"]) if (b["tp"] + b["fn"]) else 1.0
        f1 = 2 * p * r / (p + r) if (p + r) else 0.0
        return {**b, "precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4)}

    review_cost = (total_review_seconds / 3600.0) * reviewer_rate_usd
    total_cost = total_engine_cost + review_cost
    return {
        "overall": _prf({"tp": total_tp, "fp": total_fp, "fn": total_fn}),
        "doc_counts": {
            "total": len(results),
            "accepted": len(results) - reviewed_docs - rejected_docs,
            "needs_review": reviewed_docs,
            "rejected": rejected_docs,
            "total_pages": total_pages,
        },
        "citation_coverage": round(verified_fields / non_null_fields, 4) if non_null_fields else 1.0,
        "verified_non_null_fields": verified_fields,
        "total_non_null_fields": non_null_fields,
        "review_volume_rate": round((reviewed_docs + rejected_docs) / max(1, len(results)), 4),
        "escape_rate": round(auto_accepted_errors / auto_accepted_fields, 4) if auto_accepted_fields else 0.0,
        "auto_accepted_fields": auto_accepted_fields,
        "auto_accepted_errors": auto_accepted_errors,
        "cost": {
            "reviewer_rate_usd_per_hr": reviewer_rate_usd,
            "engine_cost_usd": round(total_engine_cost, 4),
            "total_review_seconds": round(total_review_seconds, 2),
            "review_cost_usd": round(review_cost, 4),
            "total_cost_usd": round(total_cost, 4),
            "engine_cost_per_page_usd": round(total_engine_cost / max(1, total_pages), 5),
            "cost_per_page_incl_review_usd": round(total_cost / max(1, total_pages), 5),
        },
        "per_doc_type": {k: _prf(v) for k, v in sorted(per_doc_type.items())},
        "per_field": {k: _prf(v) for k, v in sorted(per_field.items())},
        "mismatches": mismatches,
    }
