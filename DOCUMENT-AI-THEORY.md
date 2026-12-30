# Document AI: the theory

This page explains **Document AI for messy financial PDFs** from zero. It assumes Python basics, comfort with JSON, and running a notebook — no machine-learning background. Every concept maps directly to a file in `project/` and a video in the 300-minute course.

**Contents**

1. [The one-sentence answer](#1-the-one-sentence-answer)
2. [Why messy PDFs lie](#2-why-messy-pdfs-lie)
3. [Engines and page-by-page routing](#3-engines-and-page-by-page-routing)
4. [Tables and reconciliation](#4-tables-and-reconciliation)
5. [Schema-first extraction and page evidence](#5-schema-first-extraction-and-page-evidence)
6. [Layered validation, confidence, and review queues](#6-layered-validation-confidence-and-review-queues)
7. [Multilingual Indic OCR and bad scans](#7-multilingual-indic-ocr-and-bad-scans)
8. [Measuring quality and true cost per page](#8-measuring-quality-and-true-cost-per-page)
9. [Common misunderstandings](#9-common-misunderstandings)
10. [Glossary](#10-glossary)
11. [Check your understanding](#11-check-your-understanding)
12. [30-minute teaching plan](#12-30-minute-teaching-plan)

---

## 1. The one-sentence answer

> **Trusted Document AI turns messy financial PDFs into JSON a reviewer can trust — every field typed by a schema, verified by rules, and traced to the page it came from.**

A demo prints JSON once. A production BFSI pipeline knows *when* it cannot read a page, *which* engine to pay for, *whether* the numbers add up, and *when* to hand a field to a human reviewer.

---

## 2. Why messy PDFs lie

PDF is a **painting format**, not a spreadsheet or database. It stores drawing instructions ("place glyph X at coordinate `(x, y)`"), which causes **7 recurring failure modes**:

| Code | Failure mode | What naive `get_text()` does |
|---|---|---|
| `F1` | Scanned image-only page | Returns `""` (empty string) with zero warning |
| `F2` | Broken Unicode CMap | Returns shifted mojibake like `Edqn Qdph` instead of `Bank Name` |
| `F3` | Multi-column reading order | Reads across columns, mixing unrelated labels and values |
| `F4` | Borderless or split tables | Drops rows or repeats headers across bank statement pages |
| `F5` | Rotated, skewed, or low-DPI scans | Turns `0` into `O`, `5` into `6`, or breaks line segmentation |
| `F6` | Bilingual Hindi / Bengali fonts | Loses Devanagari/Bengali ligatures, matras, and Indic digits (`०-९`, `০-৯`) |
| `F7` | Stamps, watermarks, merged headers | Overlays words (`DRAFT`, `COPY`) or conflicting notes over key numbers |

See `project/docai/failures.py`.

---

## 3. Engines and page-by-page routing

Real financial packets mix clean digital pages and messy scans. Sending every page to a vision model wastes money and latency; sending every page to a plain text parser drops recall silently.

Route **each page individually** to the cheapest engine that reads it reliably:

1. **Text parsers (`PyMuPDF`)** — fastest and cheapest for clean digital text layers.
2. **Layout parsers (`pdfplumber`, `Docling`)** — preserves tables, columns, and reading order.
3. **CPU OCR (`Tesseract eng/hin/ben`, `RapidOCR`)** — reads scanned images on a CPU with zero API bill.
4. **Hosted document model (with spend cap) or open VLM on a 16 GB GPU** — reserved for hard, garbled, or complex pages.

Always wrap hosted calls in a **hard spend cap** (`DOCAI_SPEND_CAP_USD`) and keep **saved model outputs** for deterministic CPU-only labs. See `project/docai/engines.py`.

---

## 4. Tables and reconciliation

In a bank statement, an extraction that gets 99% of characters right can still be catastrophically wrong if it drops one debit row or flips `Dr` and `Cr`. Use arithmetic invariants as a lie detector:

```text
opening_balance + total_credits - total_debits == closing_balance
```

Check both the summary equation and every row's running balance across page breaks. See `project/docai/tables.py`.

---

## 5. Schema-first extraction and page evidence

- **Schema first (`Pydantic v2` + `JSON Schema`)**: define allowed keys, types, enums, and `extra="forbid"` *before* writing extraction code. Every document yields either schema-valid JSON or a **reasoned rejection** (`outcome="rejected"` + `rejection_reason`).
- **Every field needs a receipt (`PageEvidence`)**: attach `{page, quote, engine, verified, match_score}` to every non-null field. Verify that the cited quote actually appears on the cited page using exact normalized match first, then `rapidfuzz` fuzzy matching (or stdlib `difflib` fallback). Target: **≥ 95% verified citation coverage**.

See `project/docai/schemas.py` and `project/docai/evidence.py`.

---

## 6. Layered validation, confidence, and review queues

Three deterministic validation layers catch distinct error classes:

1. **Format rules** — GSTIN, PAN, IFSC, ISO dates, sign constraints, KYC status.
2. **Arithmetic rules** — statement reconciliation, `subtotal + CGST + SGST == grand_total`, `gross - deductions == net_pay`, `approved <= claimed`.
3. **Cross-document rules** — PAN-to-name mismatches, duplicate invoice/claim/application IDs across a batch.

Never trust raw LLM self-reported confidence alone. Calibrate confidence from engine/OCR reliability, citation verification score, and validation rule outcomes, then route uncertain fields to a **human review queue** with estimated review time. See `project/docai/validate.py` and `project/docai/review.py`.

---

## 7. Multilingual Indic OCR and bad scans

An aggregate OCR score across English-heavy PDFs hides poor Bengali or Hindi accuracy. Always:
- Detect dominant script per page (`en`, `hi+en`, `bn+en`, `mixed`).
- Preprocess low-DPI/skewed scans (grayscale, upscale, deskew, contrast, sharpen).
- Normalize Devanagari (`०-९`) and Bengali (`০-৯`) numerals to ASCII `0-9` for arithmetic while preserving original quotes as evidence.
- Report **CER** (Character Error Rate) and **WER** (Word Error Rate) **separately per language**.

See `project/docai/multilingual.py`.

---

## 8. Measuring quality and true cost per page

Freeze `data/matching_rules.md` **before** comparing engines:
- **Exact match** for IDs, codes, dates, booleans, counts.
- **Numeric tolerance (`±0.01`)** for currency amounts.
- **Normalized fuzzy match (`>= 90`)** for names and entities.

Track five numbers together:
1. **Field precision & recall** (per field and per document type)
2. **Citation coverage** (`verified non-null / total non-null`, target ≥ 95%)
3. **Review volume** (`docs needing review or rejected / total docs`)
4. **Escape rate** (`wrong auto-accepted fields / total auto-accepted fields`)
5. **Cost per page including review time**: `(engine_cost + (review_seconds / 3600) * reviewer_hourly_rate) / total_pages`

---

## 9. Common misunderstandings

| Myth | Reality |
|---|---|
| "Valid JSON means trusted JSON." | Valid JSON only guarantees shape, not factual accuracy or reconciliation. |
| "Just send every PDF to the biggest VLM." | That inflates cost per page and latency without replacing arithmetic or cross-doc checks. |
| "Model self-reported confidence is calibrated." | Models are frequently overconfident on misread digits and wrong-page citations. |
| "Overall OCR accuracy tells the whole story." | It hides uneven Bengali and Hindi error rates on conjuncts and matras. |
| "Cheapest OCR engine = lowest cost per page." | If it triggers heavy manual review, human review cost dominates the bill. |

---

## 10. Glossary

- **CMap (Character Map):** PDF table mapping glyph IDs to Unicode characters; when broken, text extraction emits mojibake.
- **CER / WER:** Character Error Rate and Word Error Rate computed via Levenshtein edit distance normalized by reference length.
- **Citation coverage:** Share of non-null extracted fields whose page quote is verified against the cited PDF page.
- **Escape rate:** Share of auto-accepted fields that are actually incorrect (errors that bypassed review).
- **Reasoned rejection:** Explicit structured outcome when a document cannot safely yield valid extraction JSON.
- **Reconciliation:** Verifying that extracted table rows and summary totals satisfy accounting identities.
- **Spend cap:** Hard USD ceiling enforced before dispatching paid hosted document-model calls.

---

## 11. Check your understanding

1. Which failure mode gives empty text with zero warnings? *(F1: scanned image-only PDF.)*
2. Why does `DOC-09` fail arithmetic validation even though every single field passes format validation? *(Closing balance disagrees with `opening + credits - debits` by 500.00.)*
3. Why did `no_review_queue` show a non-zero escape rate in the verified run while `full_with_saved_vlm` hit `0.0%`? *(Because low-confidence/invalid fields were auto-accepted instead of routed to reviewers.)*
4. Why measure Bengali and Hindi CER/WER separately? *(Overall averages mask uneven Indic OCR accuracy.)*
5. When can an OCR-plus-rules CPU path beat a VLM on cost per page? *(When clean digital pages dominate and review volume stays controlled.)*

---

## 12. 30-minute teaching plan

1. **0–6 min:** Cold open — show a silent empty extraction (`DOC-03`) and garbled CMap (`DOC-04`).
2. **6–12 min:** Page-by-page engine routing & spend cap vs. CPU-only OCR fallback.
3. **12–18 min:** Bank statement reconciliation (`DOC-01` pass vs. `DOC-09` fail).
4. **18–24 min:** Schema-first Pydantic v2 + page evidence receipt (`DOC-16` caught citation) + 3 validation layers.
5. **24–30 min:** Review queues, Indic CER/WER, escape rate, and true cost per page incl. review time.
