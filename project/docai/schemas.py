"""Module 3 (Video 4): Schema-first extraction contracts with Pydantic v2 and JSON Schema."""
from __future__ import annotations

import json
from typing import Any, Dict, Generic, List, Literal, Optional, Type, TypeVar

from jsonschema import Draft202012Validator
from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")

DocType = Literal[
    "bank_statement",
    "gst_invoice",
    "salary_slip",
    "insurance_claim",
    "account_opening",
]
FieldStatus = Literal["accepted", "needs_review", "rejected", "missing"]
DocOutcome = Literal["accepted", "needs_review", "rejected"]


class PageEvidence(BaseModel):
    """Receipt tying one extracted field value to the exact PDF page it came from."""
    model_config = ConfigDict(extra="forbid")

    page: int = Field(ge=1, description="1-indexed source PDF page number.")
    quote: str = Field(min_length=1, max_length=400, description="Verbatim text snippet on the cited page.")
    engine: str = Field(min_length=1, max_length=64)
    verified: bool = False
    match_score: float = Field(default=0.0, ge=0.0, le=100.0)


class EvidencedField(BaseModel, Generic[T]):
    """Wrapper ensuring every extracted field carries typed value, receipt, confidence, and issues."""
    model_config = ConfigDict(extra="forbid")

    value: Optional[T] = None
    evidence: Optional[PageEvidence] = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    ocr_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    status: FieldStatus = "missing"
    issues: List[str] = Field(default_factory=list)


class BankStatementFields(BaseModel):
    model_config = ConfigDict(extra="forbid")
    account_holder: EvidencedField[str]
    account_number: EvidencedField[str]
    ifsc: EvidencedField[str]
    statement_start: EvidencedField[str]
    statement_end: EvidencedField[str]
    opening_balance: EvidencedField[float]
    total_credits: EvidencedField[float]
    total_debits: EvidencedField[float]
    closing_balance: EvidencedField[float]
    transaction_count: EvidencedField[int]


class GSTInvoiceFields(BaseModel):
    model_config = ConfigDict(extra="forbid")
    invoice_number: EvidencedField[str]
    invoice_date: EvidencedField[str]
    vendor_name: EvidencedField[str]
    gstin: EvidencedField[str]
    buyer_name: EvidencedField[str]
    subtotal: EvidencedField[float]
    cgst: EvidencedField[float]
    sgst: EvidencedField[float]
    grand_total: EvidencedField[float]


class SalarySlipFields(BaseModel):
    model_config = ConfigDict(extra="forbid")
    employer_name: EvidencedField[str]
    employee_name: EvidencedField[str]
    employee_id: EvidencedField[str]
    pan: EvidencedField[str]
    pay_period: EvidencedField[str]
    basic_pay: EvidencedField[float]
    hra: EvidencedField[float]
    allowances: EvidencedField[float]
    gross_pay: EvidencedField[float]
    pf_deduction: EvidencedField[float]
    tds_deduction: EvidencedField[float]
    total_deductions: EvidencedField[float]
    net_pay: EvidencedField[float]


class InsuranceClaimFields(BaseModel):
    model_config = ConfigDict(extra="forbid")
    claim_id: EvidencedField[str]
    policy_number: EvidencedField[str]
    claimant_name: EvidencedField[str]
    claim_type: EvidencedField[str]
    incident_date: EvidencedField[str]
    claimed_amount: EvidencedField[float]
    approved_amount: EvidencedField[float]


class AccountOpeningFields(BaseModel):
    model_config = ConfigDict(extra="forbid")
    application_id: EvidencedField[str]
    applicant_name: EvidencedField[str]
    dob: EvidencedField[str]
    pan: EvidencedField[str]
    account_type: EvidencedField[str]
    ifsc: EvidencedField[str]
    kyc_verified: EvidencedField[bool]
    consent_signed: EvidencedField[bool]


SCHEMA_BY_TYPE: Dict[str, Type[BaseModel]] = {
    "bank_statement": BankStatementFields,
    "gst_invoice": GSTInvoiceFields,
    "salary_slip": SalarySlipFields,
    "insurance_claim": InsuranceClaimFields,
    "account_opening": AccountOpeningFields,
}


class DocumentResult(BaseModel):
    """Top-level trusted JSON output: either schema-valid data or a reasoned rejection."""
    model_config = ConfigDict(extra="forbid")

    doc_id: str
    doc_type: DocType
    document_language: str
    outcome: DocOutcome
    rejection_reason: Optional[str] = None
    engine_summary: List[str] = Field(default_factory=list)
    page_count: int = Field(ge=1)
    engine_cost_usd: float = Field(ge=0.0)
    review_seconds: float = Field(default=0.0, ge=0.0)
    citation_coverage: float = Field(default=0.0, ge=0.0, le=1.0)
    document_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    validation_issues: List[str] = Field(default_factory=list)
    fields: Dict[str, EvidencedField[Any]] = Field(default_factory=dict)


def export_json_schemas() -> Dict[str, Dict[str, Any]]:
    """Export JSON Schema (Draft 2020-12) definitions for DocumentResult and all 5 doc types."""
    out = {"document_result": DocumentResult.model_json_schema()}
    for dtype, cls in SCHEMA_BY_TYPE.items():
        out[dtype] = cls.model_json_schema()
    return out


def validate_against_schema(result_dict: Dict[str, Any]) -> tuple[bool, List[str]]:
    """Validate serialized DocumentResult against both Pydantic v2 and exported JSON Schema."""
    errors: List[str] = []
    try:
        parsed = DocumentResult.model_validate(result_dict)
    except Exception as exc:
        return False, [f"pydantic_error: {exc}"]

    if parsed.outcome != "rejected":
        field_model = SCHEMA_BY_TYPE[parsed.doc_type]
        try:
            field_model.model_validate({k: v.model_dump() for k, v in parsed.fields.items()})
        except Exception as exc:
            errors.append(f"field_schema_error: {exc}")

    jschema = DocumentResult.model_json_schema()
    validator = Draft202012Validator(jschema)
    for err in validator.iter_errors(result_dict):
        errors.append(f"jsonschema_error: {err.message}")

    return len(errors) == 0, errors


if __name__ == "__main__":
    schemas = export_json_schemas()
    print(json.dumps({k: {"title": v.get("title"), "properties": list(v.get("properties", {}).keys())} for k, v in schemas.items()}, indent=2))
