"""Module 2 (Video 3): Bank statement table extraction and arithmetic reconciliation."""
from __future__ import annotations

import argparse
import json
import re
from typing import Any, Callable, Dict, List, Optional

from .dataset import ROOT, load_manifest, load_saved_output
from .engines import extract_document_pages
from .multilingual import normalize_digits

RE_TXN_ROW = re.compile(
    r"^(?P<date>\d{4}-\d{2}-\d{2})\s+(?P<desc>[A-Za-z0-9_\-]+)\s+"
    r"(?P<debit>\d[\d,]*\.\d{2})\s+(?P<credit>\d[\d,]*\.\d{2})\s+(?P<balance>-?\d[\d,]*\.\d{2})$"
)
RE_SUMMARY_NUM = {
    "opening_balance": re.compile(r"Opening Balance:\s*([^\s]+)", re.IGNORECASE),
    "total_credits": re.compile(r"Total Credits:\s*([^\s]+)", re.IGNORECASE),
    "total_debits": re.compile(r"Total Debits:\s*([^\s]+)", re.IGNORECASE),
    "closing_balance": re.compile(r"Closing Balance:\s*([^\s]+)", re.IGNORECASE),
}


def parse_amount(raw: str) -> float:
    """Parse Indian/Western formatted amounts, Dr/parentheses negatives, and Indic digits."""
    s = normalize_digits(str(raw)).strip()
    negative = False
    if s.startswith("(") and s.endswith(")"):
        negative = True
        s = s[1:-1]
    if s.lower().endswith("dr"):
        negative = True
        s = s[:-2]
    elif s.lower().endswith("cr"):
        s = s[:-2]
    s = re.sub(r"[₹$,\s]|Rs\.?|INR", "", s, flags=re.IGNORECASE)
    val = float(s)
    return round(-val if negative else val, 2)


def extract_statement_transactions(pages_text: List[str]) -> Dict[str, Any]:
    """Extract multi-page borderless bank statement rows and summary balances."""
    txns: List[Dict[str, Any]] = []
    summary: Dict[str, Optional[float]] = {k: None for k in RE_SUMMARY_NUM}

    for p_no, text in enumerate(pages_text, start=1):
        for raw_line in text.splitlines():
            line = normalize_digits(raw_line).strip()
            if not line:
                continue
            m = RE_TXN_ROW.match(line)
            if m:
                txns.append({
                    "page": p_no,
                    "date": m.group("date"),
                    "description": m.group("desc"),
                    "debit": parse_amount(m.group("debit")),
                    "credit": parse_amount(m.group("credit")),
                    "balance": parse_amount(m.group("balance")),
                })
                continue
            for key, pat in RE_SUMMARY_NUM.items():
                sm = pat.search(line)
                if sm and summary[key] is None:
                    try:
                        summary[key] = parse_amount(sm.group(1))
                    except ValueError:
                        pass

    return {"transactions": txns, "summary": summary}


def reconcile_bank_statement(
    transactions: List[Dict[str, Any]],
    opening_balance: float,
    total_credits: float,
    total_debits: float,
    closing_balance: float,
    tolerance: float = 0.01,
    emit: Optional[Callable[..., None]] = None,
    doc_id: str = "",
) -> Dict[str, Any]:
    """Reconcile summary equation and row-by-row running balance across pages."""
    issues: List[str] = []
    row_credits = round(sum(float(t["credit"]) for t in transactions), 2)
    row_debits = round(sum(float(t["debit"]) for t in transactions), 2)
    expected_closing = round(opening_balance + total_credits - total_debits, 2)
    row_closing = round(opening_balance + row_credits - row_debits, 2)

    if abs(expected_closing - closing_balance) > tolerance:
        issues.append(
            f"summary_mismatch: opening({opening_balance:.2f})+credits({total_credits:.2f})-debits({total_debits:.2f})"
            f"={expected_closing:.2f} != closing({closing_balance:.2f})"
        )
    if transactions:
        if abs(row_credits - total_credits) > tolerance:
            issues.append(f"row_credits_mismatch: rows={row_credits:.2f} != summary={total_credits:.2f}")
        if abs(row_debits - total_debits) > tolerance:
            issues.append(f"row_debits_mismatch: rows={row_debits:.2f} != summary={total_debits:.2f}")
        if abs(row_closing - closing_balance) > tolerance:
            issues.append(f"row_closing_mismatch: rows={row_closing:.2f} != closing={closing_balance:.2f}")

        running = opening_balance
        for idx, txn in enumerate(transactions, start=1):
            running = round(running + float(txn["credit"]) - float(txn["debit"]), 2)
            if abs(running - float(txn["balance"])) > tolerance:
                issues.append(f"running_balance_break_row_{idx}: expected={running:.2f}, got={float(txn['balance']):.2f}")

    ok = len(issues) == 0
    if not ok and emit:
        emit("table_reconcile_failed", doc_id=doc_id, issues=issues)
    return {
        "reconciled": ok,
        "transaction_count": len(transactions),
        "row_credits": row_credits,
        "row_debits": row_debits,
        "expected_closing": expected_closing,
        "printed_closing": closing_balance,
        "diff": round(closing_balance - expected_closing, 2),
        "issues": issues,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract and reconcile a synthetic bank statement table.")
    parser.add_argument("doc_id", help="Bank statement ID, e.g. DOC-01 or DOC-09")
    args = parser.parse_args()

    manifest = load_manifest()
    meta = {d["doc_id"]: d for d in manifest["documents"]}[args.doc_id]
    pages = extract_document_pages(ROOT / meta["pdf_relpath"], args.doc_id, allow_vlm=True)
    extracted = extract_statement_transactions([p.text for p in pages])
    txns = extracted["transactions"]
    s = extracted["summary"]

    # Fallback to saved parsed rows if scanned/garbled page omitted spacing
    if not txns:
        saved = load_saved_output(args.doc_id)
        txns = saved["transactions"]
        f = saved["fields"]
        s = {k: float(f[k]["value"]) for k in ("opening_balance", "total_credits", "total_debits", "closing_balance")}

    rec = reconcile_bank_statement(
        txns,
        opening_balance=s["opening_balance"] or 0.0,
        total_credits=s["total_credits"] or 0.0,
        total_debits=s["total_debits"] or 0.0,
        closing_balance=s["closing_balance"] or 0.0,
        doc_id=args.doc_id,
    )
    print(json.dumps({"doc_id": args.doc_id, "summary": s, "reconciliation": rec}, indent=2))


if __name__ == "__main__":
    main()
