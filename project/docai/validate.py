"""Module 4 (Video 6): Layered validation — format, arithmetic, and cross-document rules."""
from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional

from .multilingual import normalize_digits
from .schemas import DocumentResult, EvidencedField

RE_GSTIN = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
RE_PAN = re.compile(r"^[A-Z]{5}\d{4}[A-Z]$")
RE_IFSC = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")
RE_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RE_PAY_PERIOD = re.compile(r"^\d{4}-\d{2}$")


def _val(fields: Dict[str, EvidencedField[Any]], key: str) -> Any:
    f = fields.get(key)
    return f.value if f is not None else None


def _flag(fields: Dict[str, EvidencedField[Any]], issues: List[str], key: str, msg: str, emit: Optional[Callable[..., None]], doc_id: str, layer: str) -> None:
    issues.append(f"[{layer}] {key}: {msg}")
    if key in fields and msg not in fields[key].issues:
        fields[key].issues.append(f"{layer}:{msg}")
    if emit:
        emit("validation_failed", doc_id=doc_id, layer=layer, field=key, reason=msg)


def validate_format(doc_type: str, fields: Dict[str, EvidencedField[Any]], emit: Optional[Callable[..., None]] = None, doc_id: str = "") -> List[str]:
    """Layer 1: Regex, identifier, ISO date, and sign checks."""
    issues: List[str] = []

    def check_pat(key: str, pat: re.Pattern[str], label: str) -> None:
        v = _val(fields, key)
        if v is None:
            return
        norm = normalize_digits(str(v)).strip().upper()
        if not pat.match(norm):
            _flag(fields, issues, key, f"invalid_{label}:{norm}", emit, doc_id, "format")

    check_pat("gstin", RE_GSTIN, "gstin")
    check_pat("pan", RE_PAN, "pan")
    check_pat("ifsc", RE_IFSC, "ifsc")
    for date_key in ("statement_start", "statement_end", "invoice_date", "incident_date", "dob"):
        check_pat(date_key, RE_ISO_DATE, "iso_date")
    check_pat("pay_period", RE_PAY_PERIOD, "pay_period")

    for money_key in (
        "opening_balance", "total_credits", "total_debits", "closing_balance",
        "subtotal", "cgst", "sgst", "grand_total",
        "basic_pay", "hra", "allowances", "gross_pay",
        "pf_deduction", "tds_deduction", "total_deductions", "net_pay",
        "claimed_amount", "approved_amount",
    ):
        v = _val(fields, money_key)
        if v is not None and float(v) < 0 and money_key != "closing_balance":
            _flag(fields, issues, money_key, f"negative_amount:{v}", emit, doc_id, "format")

    if doc_type == "account_opening" and _val(fields, "kyc_verified") is False:
        _flag(fields, issues, "kyc_verified", "kyc_not_verified", emit, doc_id, "format")

    return issues


def validate_arithmetic(doc_type: str, fields: Dict[str, EvidencedField[Any]], tol: float = 0.01, emit: Optional[Callable[..., None]] = None, doc_id: str = "") -> List[str]:
    """Layer 2: Deterministic financial arithmetic invariants per document type."""
    issues: List[str] = []

    if doc_type == "bank_statement":
        op, cr, dr, cl = _val(fields, "opening_balance"), _val(fields, "total_credits"), _val(fields, "total_debits"), _val(fields, "closing_balance")
        if all(x is not None for x in (op, cr, dr, cl)):
            expected = round(float(op) + float(cr) - float(dr), 2)
            if abs(expected - float(cl)) > tol:
                _flag(fields, issues, "closing_balance", f"reconciliation_failed:expected={expected:.2f},got={float(cl):.2f}", emit, doc_id, "arithmetic")

    elif doc_type == "gst_invoice":
        sub, cgst, sgst, gt = _val(fields, "subtotal"), _val(fields, "cgst"), _val(fields, "sgst"), _val(fields, "grand_total")
        if all(x is not None for x in (sub, cgst, sgst, gt)):
            expected = round(float(sub) + float(cgst) + float(sgst), 2)
            if abs(expected - float(gt)) > tol:
                _flag(fields, issues, "grand_total", f"invoice_total_mismatch:expected={expected:.2f},got={float(gt):.2f}", emit, doc_id, "arithmetic")
            if abs(float(cgst) - float(sgst)) > tol:
                _flag(fields, issues, "cgst", f"cgst_sgst_asymmetry:{cgst}!={sgst}", emit, doc_id, "arithmetic")

    elif doc_type == "salary_slip":
        basic, hra, allow, gross = _val(fields, "basic_pay"), _val(fields, "hra"), _val(fields, "allowances"), _val(fields, "gross_pay")
        pf, tds, ded, net = _val(fields, "pf_deduction"), _val(fields, "tds_deduction"), _val(fields, "total_deductions"), _val(fields, "net_pay")
        if all(x is not None for x in (basic, hra, allow, gross)):
            exp_gross = round(float(basic) + float(hra) + float(allow), 2)
            if abs(exp_gross - float(gross)) > tol:
                _flag(fields, issues, "gross_pay", f"gross_mismatch:expected={exp_gross:.2f},got={float(gross):.2f}", emit, doc_id, "arithmetic")
        if all(x is not None for x in (pf, tds, ded)):
            exp_ded = round(float(pf) + float(tds), 2)
            if abs(exp_ded - float(ded)) > tol:
                _flag(fields, issues, "total_deductions", f"deduction_mismatch:expected={exp_ded:.2f},got={float(ded):.2f}", emit, doc_id, "arithmetic")
        if all(x is not None for x in (gross, ded, net)):
            exp_net = round(float(gross) - float(ded), 2)
            if abs(exp_net - float(net)) > tol:
                _flag(fields, issues, "net_pay", f"net_pay_mismatch:expected={exp_net:.2f},got={float(net):.2f}", emit, doc_id, "arithmetic")

    elif doc_type == "insurance_claim":
        claimed, approved = _val(fields, "claimed_amount"), _val(fields, "approved_amount")
        if claimed is not None and approved is not None and float(approved) > float(claimed) + tol:
            _flag(fields, issues, "approved_amount", f"approved_exceeds_claimed:{float(approved):.2f}>{float(claimed):.2f}", emit, doc_id, "arithmetic")

    return issues


def validate_cross_document(results: List[DocumentResult], emit: Optional[Callable[..., None]] = None) -> List[str]:
    """Layer 3: Cross-document consistency checks across the batch."""
    issues: List[str] = []
    seen_pan_name: Dict[str, tuple[str, str]] = {}
    for res in results:
        if res.outcome == "rejected":
            continue
        pan_val = _val(res.fields, "pan")
        person = _val(res.fields, "employee_name") or _val(res.fields, "applicant_name")
        if pan_val and person:
            key = str(pan_val).strip().upper()
            if key in seen_pan_name:
                prev_doc, prev_name = seen_pan_name[key]
                if prev_name.lower() != str(person).strip().lower():
                    msg = f"pan_name_conflict:{key}:{prev_doc}({prev_name})!={res.doc_id}({person})"
                    issues.append(f"[cross_doc] {res.doc_id}: {msg}")
                    res.validation_issues.append(f"[cross_doc] {msg}")
                    if emit:
                        emit("validation_failed", doc_id=res.doc_id, layer="cross_doc", field="pan", reason=msg)
            else:
                seen_pan_name[key] = (res.doc_id, str(person).strip())

    # Also detect duplicate invoice numbers or claim IDs
    for id_field in ("invoice_number", "claim_id", "application_id"):
        seen: Dict[str, str] = {}
        for res in results:
            if res.outcome == "rejected":
                continue
            val = _val(res.fields, id_field)
            if val is None:
                continue
            key = str(val).strip().upper()
            if key in seen:
                msg = f"duplicate_{id_field}:{key}:matches_{seen[key]}"
                issues.append(f"[cross_doc] {res.doc_id}: {msg}")
                res.validation_issues.append(f"[cross_doc] {msg}")
                if emit:
                    emit("validation_failed", doc_id=res.doc_id, layer="cross_doc", field=id_field, reason=msg)
            else:
                seen[key] = res.doc_id
    return issues
