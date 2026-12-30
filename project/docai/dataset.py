"""Module 1 (Video 1) & Capstone: MixedBatch-50 synthetic BFSI dataset generator and loader.

Generates 50 purely synthetic PDFs:
  - 10 bank statements      (DOC-01 .. DOC-10)
  - 10 GST invoices         (DOC-11 .. DOC-20)
  - 10 salary slips         (DOC-21 .. DOC-30)
  - 10 insurance claims     (DOC-31 .. DOC-40)
  - 10 account-opening forms(DOC-41 .. DOC-50)
Exactly 10 documents are bilingual (5 Hindi/English + 5 Bengali/English, 2 per type).

Also writes:
  - data/manifest.json                (document metadata, page counts, failure tags — NO gold answers)
  - data/gold/<doc_id>.json           (independent evaluator ground truth)
  - data/saved_model_outputs/<doc_id>.json  (saved OCR/VLM outputs for CPU-only/offline labs)
  - data/language_samples.json        (controlled EN/HI/BN OCR benchmark samples for Video 8)
"""
from __future__ import annotations

import hashlib
import io
import json
import random
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pymupdf  # PyMuPDF
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PDF_DIR = DATA_DIR / "pdfs"
GOLD_DIR = DATA_DIR / "gold"
SAVED_DIR = DATA_DIR / "saved_model_outputs"
MANIFEST_PATH = DATA_DIR / "manifest.json"
LANG_SAMPLES_PATH = DATA_DIR / "language_samples.json"

FAILURE_MODES = {
    "F1_scanned_image_only": "Rasterized image-only PDF with no embedded text layer",
    "F2_broken_unicode_cmap": "Corrupted / mojibake character map in embedded PDF text",
    "F3_multi_column_reading_order": "Two-column layout where naive text reads across columns",
    "F4_borderless_or_split_table": "Borderless or multi-page bank statement table with page breaks",
    "F5_rotated_skewed_low_dpi": "Skewed/rotated low-contrast noisy scan",
    "F6_bilingual_indic_font": "Bilingual Hindi (Devanagari) or Bengali script mixed with English",
    "F7_merged_header_or_stamp_noise": "Stamp/watermark overlay, merged headers, or conflicting note",
}

SYNTH_NAMES = [
    "Aarav Sharma", "Meera Nair", "Rohan Kulkarni", "Priya Banerjee", "Vikram Desai",
    "Ananya Iyer", "Suresh Patel", "Kavita Chatterjee", "Arjun Verma", "Neha Joshi",
    "Deepak Rao", "Ritika Sen", "Karan Mehta", "Sunita Das", "Nitin Gupta",
    "Pooja Reddy", "Amitabh Bose", "Shreya Menon", "Rajesh Khanna", "Divya Kapoor",
]

INDIC_LABELS = {
    "hi": {
        "bank_statement": "बैंक विवरण / Bank Statement",
        "gst_invoice": "जीएसटी कर चालान / GST Tax Invoice",
        "salary_slip": "वेतन पर्ची / Salary Slip",
        "insurance_claim": "बीमा दावा प्रपत्र / Insurance Claim Form",
        "account_opening": "खाता खोलने का प्रपत्र / Account Opening Form",
        "holder": "खाताधारक / Account Holder",
        "total": "कुल राशि / Grand Total",
        "net_pay": "शुद्ध वेतन / Net Pay",
        "claimed": "दावा राशि / Claimed Amount",
        "applicant": "आवेदक / Applicant",
        "digits_map": str.maketrans("0123456789", "०१२३४५६७८९"),
    },
    "bn": {
        "bank_statement": "ব্যাংক বিবরণী / Bank Statement",
        "gst_invoice": "জিএসটি কর চালান / GST Tax Invoice",
        "salary_slip": "বেতন স্লিপ / Salary Slip",
        "insurance_claim": "বীমা দাবি ফর্ম / Insurance Claim Form",
        "account_opening": "অ্যাকাউন্ট খোলার ফর্ম / Account Opening Form",
        "holder": "অ্যাকাউন্টধারী / Account Holder",
        "total": "মোট টাকা / Grand Total",
        "net_pay": "নিট বেতন / Net Pay",
        "claimed": "দাবিকৃত অর্থ / Claimed Amount",
        "applicant": "আবেদনকারী / Applicant",
        "digits_map": str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"),
    },
}

DEFAULT_PIL_FONT_CANDIDATES = [
    r"C:\Windows\Fonts\Nirmala.ttc",
    r"C:\Windows\Fonts\arial.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
]


def _pick_font(size: int = 18) -> ImageFont.ImageFont:
    for path in DEFAULT_PIL_FONT_CANDIDATES:
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _mojabike_text(text: str) -> str:
    """Create a deterministic broken-CMap / shifted-glyph representation."""
    out = []
    for ch in text:
        if "A" <= ch <= "Z":
            out.append(chr(((ord(ch) - 65 + 3) % 26) + 65))
        elif "a" <= ch <= "z":
            out.append(chr(((ord(ch) - 97 + 3) % 26) + 97))
        elif "0" <= ch <= "9":
            out.append(chr(((ord(ch) - 48 + 5) % 10) + 48))
        else:
            out.append(ch)
    return "".join(out)


def _render_lines_to_image(
    lines: List[str],
    skew_deg: float = 0.0,
    low_dpi: bool = False,
    watermark: str | None = None,
    seed: int = 0,
) -> bytes:
    """Render lines into a synthetic PNG scan image, optionally skewed/noisy/stamped."""
    rng = random.Random(seed)
    width, height = (900, 1270) if low_dpi else (1240, 1754)
    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    font_size = 18 if low_dpi else 24
    font = _pick_font(font_size)
    y = 60
    line_step = 28 if low_dpi else 36
    for line in lines:
        shade = rng.randint(15, 45) if low_dpi else 20
        draw.text((55, y), line, fill=(shade, shade, shade), font=font)
        y += line_step
        if y > height - 60:
            break
    if watermark:
        wm_font = _pick_font(56)
        draw.text((160, height // 2 - 40), watermark, fill=(210, 185, 185), font=wm_font)
    if low_dpi:
        # Subtle scan speckles
        for _ in range(380):
            px, py = rng.randint(0, width - 1), rng.randint(0, height - 1)
            c = rng.randint(155, 215)
            draw.point((px, py), fill=(c, c, c))
    if abs(skew_deg) > 0.1:
        img = img.rotate(skew_deg, expand=False, fillcolor=(248, 248, 248))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _write_text_page(page: pymupdf.Page, lines: List[str], font_size: float = 10.5, start_y: float = 52.0, step: float = 17.0, two_col: bool = False, watermark: str | None = None, unicode_mode: bool = False) -> None:
    """Write readable synthetic text onto a PyMuPDF page."""
    if watermark:
        wm_pt = pymupdf.Point(110, 460)
        page.insert_text(wm_pt, watermark, fontsize=40, color=(0.86, 0.78, 0.78), morph=(wm_pt, pymupdf.Matrix(32)))

    if unicode_mode:
        html_lines = ["<div style='font-family: Nirmala UI, sans-serif; font-size: 10pt; line-height: 1.45;'>"]
        for line in lines:
            esc = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            html_lines.append(f"<div>{esc}</div>")
        html_lines.append("</div>")
        page.insert_htmlbox(pymupdf.Rect(42, 42, 553, 800), "\n".join(html_lines))
        return

    if two_col:
        mid = (len(lines) + 1) // 2
        left_lines, right_lines = lines[:mid], lines[mid:]
        for idx, line in enumerate(left_lines):
            page.insert_text((44, start_y + idx * step), line, fontsize=font_size - 0.5)
        for idx, line in enumerate(right_lines):
            page.insert_text((308, start_y + idx * step), line, fontsize=font_size - 0.5)
        page.draw_line((296, 40), (296, min(790, start_y + max(len(left_lines), len(right_lines)) * step + 10)), color=(0.75, 0.75, 0.75))
        return

    y = start_y
    for line in lines:
        page.insert_text((44, y), line, fontsize=font_size)
        y += step
        if y > 805:
            break


def _build_bank_statement(idx: int, lang: str, failure_tags: List[str]) -> Tuple[Dict[str, Any], List[List[str]], List[Dict[str, Any]]]:
    rng = random.Random(1000 + idx)
    holder = SYNTH_NAMES[idx % len(SYNTH_NAMES)]
    acct = f"50100{123456 + idx * 73}"
    ifsc = f"SYNB00{1000 + idx}"[:11]
    opening = round(12500.0 + idx * 2150.5, 2)
    txns = []
    bal = opening
    for t in range(1, 13):
        is_credit = t in (1, 5, 9)
        amt = round(rng.uniform(3500, 18000) if is_credit else rng.uniform(600, 4200), 2)
        credit = amt if is_credit else 0.0
        debit = 0.0 if is_credit else amt
        bal = round(bal + credit - debit, 2)
        desc = f"SALARY-CREDIT-{t}" if is_credit else f"MERCHANT-POS-{100 + t}"
        txns.append({
            "date": f"2026-11-{min(28, 2 * t):02d}",
            "description": desc,
            "debit": debit,
            "credit": credit,
            "balance": bal,
        })
    total_credits = round(sum(x["credit"] for x in txns), 2)
    total_debits = round(sum(x["debit"] for x in txns), 2)
    closing = round(opening + total_credits - total_debits, 2)

    # Plant one realistic corrupted source total on DOC-09 to demonstrate arithmetic review catching
    printed_closing = closing
    if idx == 9:
        printed_closing = round(closing + 500.00, 2)

    lang_key = lang.split("+")[0]
    title = INDIC_LABELS[lang_key]["bank_statement"] if lang_key in INDIC_LABELS else "SYNTHETIC BANK STATEMENT"
    p1_header = [
        title,
        f"Bank Name: Horizon Synthetic Bank",
        f"Account Holder: {holder}",
        f"Account Number: {acct}",
        f"IFSC: {ifsc}",
        f"Statement Start: 2026-11-01",
        f"Statement End: 2026-11-30",
        f"Opening Balance: {opening:.2f}",
        "",
        "DATE         DESCRIPTION         DEBIT      CREDIT     BALANCE",
    ]
    if lang_key in INDIC_LABELS:
        lbl = INDIC_LABELS[lang_key]
        p1_header.insert(2, f"{lbl['holder']}: {holder}")
        p1_header.insert(3, f"Localized Sample Total: {str(f'{closing:.2f}').translate(lbl['digits_map'])}")

    p1_rows = [
        f"{r['date']}  {r['description']:<18}  {r['debit']:>9.2f}  {r['credit']:>9.2f}  {r['balance']:>10.2f}"
        for r in txns[:6]
    ]
    p2_lines = [
        f"{title} (Continued - Page 2)",
        f"Account Number: {acct}",
        "DATE         DESCRIPTION         DEBIT      CREDIT     BALANCE",
    ] + [
        f"{r['date']}  {r['description']:<18}  {r['debit']:>9.2f}  {r['credit']:>9.2f}  {r['balance']:>10.2f}"
        for r in txns[6:]
    ] + [
        "",
        f"Total Credits: {total_credits:.2f}",
        f"Total Debits: {total_debits:.2f}",
        f"Closing Balance: {printed_closing:.2f}",
        f"Transaction Count: {len(txns)}",
    ]

    gold = {
        "doc_type": "bank_statement",
        "document_language": lang,
        "account_holder": holder,
        "account_number": acct,
        "ifsc": ifsc,
        "statement_start": "2026-11-01",
        "statement_end": "2026-11-30",
        "opening_balance": opening,
        "total_credits": total_credits,
        "total_debits": total_debits,
        "closing_balance": printed_closing,
        "transaction_count": len(txns),
    }
    return gold, [p1_header + p1_rows, p2_lines], txns


def _build_gst_invoice(idx: int, lang: str, failure_tags: List[str]) -> Tuple[Dict[str, Any], List[List[str]], List[Dict[str, Any]]]:
    rng = random.Random(2000 + idx)
    inv_no = f"INV-2026-{1000 + idx}"
    gstin = f"27AABCS{1234 + idx}A1Z5"
    vendor = ["Deccan Supplies Pvt Ltd", "Kaveri Tech Systems", "Eastern Paper Works", "Apex Office Mart"][idx % 4]
    buyer = SYNTH_NAMES[(idx + 3) % len(SYNTH_NAMES)]
    items = [
        {"item": "Cloud Hosting Units", "qty": 2, "rate": round(1500.0 + idx * 100, 2)},
        {"item": "Support Retainer", "qty": 1, "rate": round(2400.0 + rng.randint(0, 4) * 250, 2)},
    ]
    subtotal = round(sum(it["qty"] * it["rate"] for it in items), 2)
    cgst = round(subtotal * 0.09, 2)
    sgst = round(subtotal * 0.09, 2)
    grand_total = round(subtotal + cgst + sgst, 2)
    if idx == 18:
        # Planted arithmetic mismatch in synthetic invoice for validation testing
        grand_total = round(grand_total + 100.0, 2)

    lang_key = lang.split("+")[0]
    title = INDIC_LABELS[lang_key]["gst_invoice"] if lang_key in INDIC_LABELS else "SYNTHETIC GST TAX INVOICE"
    lines = [
        title,
        f"Invoice Number: {inv_no}",
        f"Invoice Date: 2026-11-{10 + (idx % 15):02d}",
        f"Vendor Name: {vendor}",
        f"GSTIN: {gstin}",
        f"Buyer Name: {buyer}",
        "",
        "ITEM                 QTY   RATE       AMOUNT",
    ]
    for it in items:
        amt = round(it["qty"] * it["rate"], 2)
        lines.append(f"{it['item']:<20} {it['qty']:>3}   {it['rate']:>9.2f}  {amt:>10.2f}")
    lines += [
        "",
        f"Subtotal: {subtotal:.2f}",
        f"CGST: {cgst:.2f}",
        f"SGST: {sgst:.2f}",
        f"Grand Total: {grand_total:.2f}",
    ]
    if lang_key in INDIC_LABELS:
        lbl = INDIC_LABELS[lang_key]
        lines.append(f"{lbl['total']}: {str(f'{grand_total:.2f}').translate(lbl['digits_map'])}")

    gold = {
        "doc_type": "gst_invoice",
        "document_language": lang,
        "invoice_number": inv_no,
        "invoice_date": f"2026-11-{10 + (idx % 15):02d}",
        "vendor_name": vendor,
        "gstin": gstin,
        "buyer_name": buyer,
        "subtotal": subtotal,
        "cgst": cgst,
        "sgst": sgst,
        "grand_total": grand_total,
    }
    return gold, [lines], items


def _build_salary_slip(idx: int, lang: str, failure_tags: List[str]) -> Tuple[Dict[str, Any], List[List[str]], List[Dict[str, Any]]]:
    emp_id = f"EMP-{4000 + idx}"
    name = SYNTH_NAMES[(idx + 1) % len(SYNTH_NAMES)]
    employer = ["Northstar FinServe Ltd", "BlueWave Analytics Pvt Ltd", "Indus Retail Ops"][idx % 3]
    pan = f"ABCDE{1200 + idx}F"
    basic = round(42000.0 + (idx % 6) * 3500.0, 2)
    hra = round(basic * 0.40, 2)
    allowances = round(6500.0 + (idx % 3) * 1000.0, 2)
    gross = round(basic + hra + allowances, 2)
    pf = round(basic * 0.12, 2)
    tds = round(gross * 0.08, 2)
    deductions = round(pf + tds, 2)
    net_pay = round(gross - deductions, 2)
    if idx == 29:
        net_pay = round(net_pay - 250.0, 2)  # planted net pay mismatch

    lang_key = lang.split("+")[0]
    title = INDIC_LABELS[lang_key]["salary_slip"] if lang_key in INDIC_LABELS else "SYNTHETIC SALARY SLIP"
    lines = [
        title,
        f"Employer Name: {employer}",
        f"Employee Name: {name}",
        f"Employee ID: {emp_id}",
        f"PAN: {pan}",
        f"Pay Period: 2026-11",
        "",
        f"Basic Pay: {basic:.2f}",
        f"HRA: {hra:.2f}",
        f"Allowances: {allowances:.2f}",
        f"Gross Pay: {gross:.2f}",
        f"PF Deduction: {pf:.2f}",
        f"TDS Deduction: {tds:.2f}",
        f"Total Deductions: {deductions:.2f}",
        f"Net Pay: {net_pay:.2f}",
    ]
    if lang_key in INDIC_LABELS:
        lbl = INDIC_LABELS[lang_key]
        lines.append(f"{lbl['net_pay']}: {str(f'{net_pay:.2f}').translate(lbl['digits_map'])}")

    gold = {
        "doc_type": "salary_slip",
        "document_language": lang,
        "employer_name": employer,
        "employee_name": name,
        "employee_id": emp_id,
        "pan": pan,
        "pay_period": "2026-11",
        "basic_pay": basic,
        "hra": hra,
        "allowances": allowances,
        "gross_pay": gross,
        "pf_deduction": pf,
        "tds_deduction": tds,
        "total_deductions": deductions,
        "net_pay": net_pay,
    }
    return gold, [lines], []


def _build_insurance_claim(idx: int, lang: str, failure_tags: List[str]) -> Tuple[Dict[str, Any], List[List[str]], List[Dict[str, Any]]]:
    claim_id = f"CLM-2026-{300 + idx}"
    policy_no = f"POL-IND-{77000 + idx}"
    claimant = SYNTH_NAMES[(idx + 5) % len(SYNTH_NAMES)]
    claim_type = ["hospitalization", "motor_damage", "opd_reimbursement"][idx % 3]
    claimed = round(18500.0 + (idx % 5) * 6200.0, 2)
    approved = round(claimed * 0.85, 2)
    if idx == 38:
        # Planted invalid over-claim approval > claimed_amount
        approved = round(claimed + 1500.0, 2)

    lang_key = lang.split("+")[0]
    title = INDIC_LABELS[lang_key]["insurance_claim"] if lang_key in INDIC_LABELS else "SYNTHETIC INSURANCE CLAIM FORM"
    lines = [
        title,
        f"Claim ID: {claim_id}",
        f"Policy Number: {policy_no}",
        f"Claimant Name: {claimant}",
        f"Claim Type: {claim_type}",
        f"Incident Date: 2026-11-{5 + (idx % 20):02d}",
        f"Claimed Amount: {claimed:.2f}",
        f"Approved Amount: {approved:.2f}",
        f"Hospital Note: Synthetic diagnostic summary for training use only.",
    ]
    if lang_key in INDIC_LABELS:
        lbl = INDIC_LABELS[lang_key]
        lines.append(f"{lbl['claimed']}: {str(f'{claimed:.2f}').translate(lbl['digits_map'])}")

    gold = {
        "doc_type": "insurance_claim",
        "document_language": lang,
        "claim_id": claim_id,
        "policy_number": policy_no,
        "claimant_name": claimant,
        "claim_type": claim_type,
        "incident_date": f"2026-11-{5 + (idx % 20):02d}",
        "claimed_amount": claimed,
        "approved_amount": approved,
    }
    return gold, [lines], []


def _build_account_opening(idx: int, lang: str, failure_tags: List[str]) -> Tuple[Dict[str, Any], List[List[str]], List[Dict[str, Any]]]:
    app_id = f"APP-2026-{500 + idx}"
    applicant = SYNTH_NAMES[(idx + 7) % len(SYNTH_NAMES)]
    pan = f"PQRSX{2200 + idx}K"
    dob = f"199{idx % 10}-0{1 + (idx % 9)}-{10 + (idx % 18):02d}"
    acct_type = ["savings", "current", "salary"][idx % 3]
    ifsc = f"SYNB00{2000 + idx}"[:11]
    kyc_verified = idx not in (49,)
    consent_signed = True
    # Keep cross-doc link on DOC-41 matching DOC-01 holder
    if idx == 41:
        applicant = SYNTH_NAMES[1 % len(SYNTH_NAMES)]
        pan = "SYNTH1001A"

    lang_key = lang.split("+")[0]
    title = INDIC_LABELS[lang_key]["account_opening"] if lang_key in INDIC_LABELS else "SYNTHETIC ACCOUNT OPENING FORM"
    lines = [
        title,
        f"Application ID: {app_id}",
        f"Applicant Name: {applicant}",
        f"Date of Birth: {dob}",
        f"PAN: {pan}",
        f"Account Type: {acct_type}",
        f"Branch IFSC: {ifsc}",
        f"KYC Verified: {'YES' if kyc_verified else 'NO'}",
        f"Consent Signed: {'YES' if consent_signed else 'NO'}",
    ]
    if lang_key in INDIC_LABELS:
        lbl = INDIC_LABELS[lang_key]
        lines.append(f"{lbl['applicant']}: {applicant}")

    gold = {
        "doc_type": "account_opening",
        "document_language": lang,
        "application_id": app_id,
        "applicant_name": applicant,
        "dob": dob,
        "pan": pan,
        "account_type": acct_type,
        "ifsc": ifsc,
        "kyc_verified": kyc_verified,
        "consent_signed": consent_signed,
    }
    return gold, [lines], []


def _assign_profile(idx: int) -> Tuple[str, str, List[str]]:
    """Return (doc_type, language, failure_tags) for DOC-01..DOC-50."""
    doc_types = ["bank_statement", "gst_invoice", "salary_slip", "insurance_claim", "account_opening"]
    group = (idx - 1) // 10
    offset = (idx - 1) % 10
    doc_type = doc_types[group]

    # Exactly 10 bilingual documents (2 per doc_type: offset 6 -> Hindi, offset 7 -> Bengali)
    if offset == 6:
        lang = "hi+en"
    elif offset == 7:
        lang = "bn+en"
    else:
        lang = "en"

    tags: List[str] = []
    if doc_type == "bank_statement":
        tags.append("F4_borderless_or_split_table")
    if offset == 2:
        tags.append("F1_scanned_image_only")
    elif offset == 3:
        tags.append("F2_broken_unicode_cmap")
    elif offset == 4:
        tags.append("F3_multi_column_reading_order")
    elif offset == 5:
        tags.extend(["F1_scanned_image_only", "F5_rotated_skewed_low_dpi"])
    elif offset == 6:
        tags.append("F6_bilingual_indic_font")
    elif offset == 7:
        tags.append("F6_bilingual_indic_font")
    elif offset == 8:
        tags.append("F7_merged_header_or_stamp_noise")
    elif offset == 9:
        tags.extend(["F7_merged_header_or_stamp_noise"])
    return doc_type, lang, tags


def _write_pdf(pdf_path: Path, pages_lines: List[List[str]], lang: str, tags: List[str], seed: int) -> None:
    """Create a synthetic PDF matching the assigned failure mode tags."""
    doc = pymupdf.open()
    is_scan = "F1_scanned_image_only" in tags
    is_broken = "F2_broken_unicode_cmap" in tags
    is_two_col = "F3_multi_column_reading_order" in tags
    is_bad_scan = "F5_rotated_skewed_low_dpi" in tags
    is_stamp = "F7_merged_header_or_stamp_noise" in tags
    unicode_mode = lang in ("hi+en", "bn+en") and not is_scan and not is_broken

    for p_idx, lines in enumerate(pages_lines, start=1):
        page = doc.new_page(width=595, height=842)
        if is_scan:
            img_bytes = _render_lines_to_image(
                lines,
                skew_deg=2.8 if is_bad_scan else 0.0,
                low_dpi=is_bad_scan,
                watermark="SYNTHETIC COPY" if is_stamp else None,
                seed=seed + p_idx,
            )
            page.insert_image(pymupdf.Rect(0, 0, 595, 842), stream=img_bytes)
        elif is_broken:
            garbled = [_mojabike_text(line) for line in lines]
            _write_text_page(page, garbled, font_size=10.0)
        else:
            _write_text_page(
                page,
                lines,
                font_size=10.0,
                two_col=is_two_col,
                watermark="DRAFT / STAMPED" if is_stamp else None,
                unicode_mode=unicode_mode,
            )

    doc.save(str(pdf_path), garbage=4, deflate=True)
    doc.close()


def _make_saved_output(doc_id: str, gold: Dict[str, Any], pages_lines: List[List[str]], txns: List[Dict[str, Any]], tags: List[str], lang: str) -> Dict[str, Any]:
    """Build deterministic saved OCR/VLM output JSON for CPU-only/offline labs.

    Simulates realistic imperfections (e.g., uneven Bengali OCR, one hallucinated citation,
    and one unparseable/rejected doc) so ablations, validation, and review queues are genuine.
    """
    fields: Dict[str, Dict[str, Any]] = {}
    all_page_texts = ["\n".join(lines) for lines in pages_lines]

    # Map each field key to an exact quote on the page where it appears
    label_map = {
        "account_holder": "Account Holder",
        "account_number": "Account Number",
        "ifsc": "IFSC",
        "statement_start": "Statement Start",
        "statement_end": "Statement End",
        "opening_balance": "Opening Balance",
        "total_credits": "Total Credits",
        "total_debits": "Total Debits",
        "closing_balance": "Closing Balance",
        "transaction_count": "Transaction Count",
        "invoice_number": "Invoice Number",
        "invoice_date": "Invoice Date",
        "vendor_name": "Vendor Name",
        "gstin": "GSTIN",
        "buyer_name": "Buyer Name",
        "subtotal": "Subtotal",
        "cgst": "CGST",
        "sgst": "SGST",
        "grand_total": "Grand Total",
        "employer_name": "Employer Name",
        "employee_name": "Employee Name",
        "employee_id": "Employee ID",
        "pan": "PAN",
        "pay_period": "Pay Period",
        "basic_pay": "Basic Pay",
        "hra": "HRA",
        "allowances": "Allowances",
        "gross_pay": "Gross Pay",
        "pf_deduction": "PF Deduction",
        "tds_deduction": "TDS Deduction",
        "total_deductions": "Total Deductions",
        "net_pay": "Net Pay",
        "claim_id": "Claim ID",
        "policy_number": "Policy Number",
        "claimant_name": "Claimant Name",
        "claim_type": "Claim Type",
        "incident_date": "Incident Date",
        "claimed_amount": "Claimed Amount",
        "approved_amount": "Approved Amount",
        "application_id": "Application ID",
        "applicant_name": "Applicant Name",
        "dob": "Date of Birth",
        "account_type": "Account Type",
        "kyc_verified": "KYC Verified",
        "consent_signed": "Consent Signed",
    }

    idx = int(doc_id.split("-")[1])
    for key, val in gold.items():
        if key in ("doc_type", "document_language"):
            continue
        label = label_map.get(key, key)
        found_page = 1
        found_quote = f"{label}: {val}"
        for p_no, lines in enumerate(pages_lines, start=1):
            for ln in lines:
                if label.lower() in ln.lower():
                    found_page = p_no
                    found_quote = ln
                    break
        ocr_conf = 0.96
        if "F5_rotated_skewed_low_dpi" in tags:
            ocr_conf = 0.78
        elif "F1_scanned_image_only" in tags:
            ocr_conf = 0.88
        elif "F2_broken_unicode_cmap" in tags:
            ocr_conf = 0.84
        elif lang == "bn+en":
            ocr_conf = 0.80
        elif lang == "hi+en":
            ocr_conf = 0.87

        pred_val = val
        pred_page = found_page
        pred_quote = found_quote

        # Controlled realistic OCR/VLM errors for teaching metrics, citation verification & review queues:
        if idx == 6 and key == "closing_balance":
            pred_val = round(float(val) + 10.0, 2)  # subtle digit misread caught by arithmetic
            ocr_conf = 0.69
        if idx == 15 and key == "gstin":
            pred_val = "27AABCS0000A1Z"  # bad format GSTIN caught by format validator
            ocr_conf = 0.74
        if idx == 16 and key == "grand_total":
            pred_page = 2  # wrong page citation caught by evidence verifier
            pred_quote = "Grand Total: 999999.00"
            ocr_conf = 0.81
        if idx == 28 and key == "employee_name":
            pred_val = val.replace("a", "o", 1) if "a" in val else val + "x"  # Bengali OCR slip
            ocr_conf = 0.72
        if idx == 33 and key == "claimed_amount":
            pred_val = round(float(val) + 500.0, 2)  # escape-rate / scan digit slip test
            ocr_conf = 0.83
        if idx == 45 and key == "pan":
            pred_val = "INVALIDPAN"  # bad PAN format caught by format rule
            ocr_conf = 0.68

        fields[key] = {
            "value": pred_val,
            "page": pred_page,
            "quote": pred_quote,
            "ocr_confidence": ocr_conf,
        }

    return {
        "doc_id": doc_id,
        "doc_type": gold["doc_type"],
        "document_language": lang,
        "engine": "vlm_or_hosted_saved",
        "model_snapshot": "saved-vlm-replay-v1",
        "pages": [{"page": i, "text": t} for i, t in enumerate(all_page_texts, start=1)],
        "transactions": txns,
        "fields": fields,
        "estimated_api_cost_usd": round(0.012 * len(all_page_texts), 4),
        "reject_hint": "unreadable_corrupt_scan_requires_rescan" if idx == 46 else None,
    }


def _build_language_samples() -> List[Dict[str, str]]:
    """Controlled OCR evaluation samples for English, Hindi, and Bengali (Video 8)."""
    return [
        {
            "id": "EN-01",
            "language": "en",
            "reference": "Account Holder: Aarav Sharma Closing Balance: 42510.50",
            "hypothesis": "Account Holder: Aarav Sharma Closing Balance: 42510.50",
        },
        {
            "id": "EN-02",
            "language": "en",
            "reference": "GSTIN: 27AABCS1245A1Z5 Grand Total: 6372.00",
            "hypothesis": "GSTIN: 27AABCS1245A1Z5 Grand Total: 6372.00",
        },
        {
            "id": "EN-03",
            "language": "en",
            "reference": "Net Pay: 54120.00 IFSC: SYNB001022",
            "hypothesis": "Net Pay: 54120.00 IFSC: SYNB001O22",
        },
        {
            "id": "HI-01",
            "language": "hi",
            "reference": "खाताधारक: आरव शर्मा कुल राशि: 6372.00",
            "hypothesis": "खाताधारक: आरव शमा कुल राशि: 6372.00",
        },
        {
            "id": "HI-02",
            "language": "hi",
            "reference": "वेतन पर्ची शुद्ध वेतन: 54120.00",
            "hypothesis": "वेतन पची शुद्ध वेतन: 54120.00",
        },
        {
            "id": "HI-03",
            "language": "hi",
            "reference": "बीमा दावा प्रपत्र दावा राशि: 24700.00",
            "hypothesis": "बीमा दावा प्रपत्र दावा राश: 24700.00",
        },
        {
            "id": "BN-01",
            "language": "bn",
            "reference": "ব্যাংক বিবরণী অ্যাকাউন্টধারী: প্রিয়া ব্যানার্জী",
            "hypothesis": "ব্যাংক বিবরনী অ্যাকাউনটধারী: প্রিয়া ব্যানাজি",
        },
        {
            "id": "BN-02",
            "language": "bn",
            "reference": "জিএসটি কর চালান মোট টাকা: 6372.00",
            "hypothesis": "জিএসটি কর চালান মত টাকা: 6372.00",
        },
        {
            "id": "BN-03",
            "language": "bn",
            "reference": "বেতন স্লিপ নিট বেতন: 54120.00",
            "hypothesis": "বেতন স্লপ নিট বেতন: 5412O.00",
        },
    ]


def generate_dataset(force: bool = False) -> Dict[str, Any]:
    """Generate MixedBatch-50 PDFs, manifest, gold labels, saved model outputs, and language samples."""
    if MANIFEST_PATH.is_file() and not force:
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    PDF_DIR.mkdir(parents=True, exist_ok=True)
    GOLD_DIR.mkdir(parents=True, exist_ok=True)
    SAVED_DIR.mkdir(parents=True, exist_ok=True)

    builders = {
        "bank_statement": _build_bank_statement,
        "gst_invoice": _build_gst_invoice,
        "salary_slip": _build_salary_slip,
        "insurance_claim": _build_insurance_claim,
        "account_opening": _build_account_opening,
    }

    docs_manifest: List[Dict[str, Any]] = []
    for idx in range(1, 51):
        doc_id = f"DOC-{idx:02d}"
        doc_type, lang, tags = _assign_profile(idx)
        gold, pages_lines, txns = builders[doc_type](idx, lang, tags)
        pdf_path = PDF_DIR / f"{doc_id}.pdf"
        _write_pdf(pdf_path, pages_lines, lang, tags, seed=5000 + idx)

        pdf_sha = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
        docs_manifest.append({
            "doc_id": doc_id,
            "doc_type": doc_type,
            "document_language": lang,
            "bilingual": lang != "en",
            "failure_tags": tags,
            "pdf_relpath": f"data/pdfs/{doc_id}.pdf",
            "page_count": len(pages_lines),
            "sha256": pdf_sha,
        })

        (GOLD_DIR / f"{doc_id}.json").write_text(
            json.dumps(gold, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        saved = _make_saved_output(doc_id, gold, pages_lines, txns, tags, lang)
        (SAVED_DIR / f"{doc_id}.json").write_text(
            json.dumps(saved, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    manifest = {
        "dataset_name": "MixedBatch-50",
        "synthetic_only": True,
        "generated_for": "Document AI: Messy PDFs to Trusted JSON",
        "document_count": len(docs_manifest),
        "bilingual_count": sum(1 for d in docs_manifest if d["bilingual"]),
        "total_pages": sum(d["page_count"] for d in docs_manifest),
        "failure_modes": FAILURE_MODES,
        "documents": docs_manifest,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    LANG_SAMPLES_PATH.write_text(
        json.dumps(_build_language_samples(), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return manifest


def load_manifest() -> Dict[str, Any]:
    """Load MixedBatch-50 manifest, generating once if absent."""
    if not MANIFEST_PATH.is_file():
        return generate_dataset()
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def load_gold(doc_id: str) -> Dict[str, Any]:
    """Load independent gold JSON for evaluator use only."""
    return json.loads((GOLD_DIR / f"{doc_id}.json").read_text(encoding="utf-8"))


def load_saved_output(doc_id: str) -> Dict[str, Any]:
    """Load saved OCR/VLM output JSON for CPU-first offline replay."""
    return json.loads((SAVED_DIR / f"{doc_id}.json").read_text(encoding="utf-8"))


def manifest_digest() -> str:
    return hashlib.sha256(MANIFEST_PATH.read_bytes()).hexdigest()


def gold_digest() -> str:
    h = hashlib.sha256()
    for p in sorted(GOLD_DIR.glob("DOC-*.json")):
        h.update(p.name.encode("utf-8"))
        h.update(p.read_bytes())
    return h.hexdigest()


if __name__ == "__main__":
    m = generate_dataset(force=True)
    print(json.dumps({
        "dataset": m["dataset_name"],
        "docs": m["document_count"],
        "bilingual": m["bilingual_count"],
        "pages": m["total_pages"],
    }, indent=2))
