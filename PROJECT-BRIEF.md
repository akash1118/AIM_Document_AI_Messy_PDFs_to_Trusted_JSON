# Project Brief

## The BFSI document problem

Lending, insurance, and accounts teams process messy financial PDFs every day: multi-page bank statements, GST invoices, salary slips, insurance claim forms, and account-opening forms. A naive PDF script pulls out strings, skips scanned pages, scrambles multi-column fields, breaks on Hindi or Bengali fonts, and quietly writes plausible-looking wrong numbers straight into downstream systems.

This course builds a **Document AI pipeline** that turns messy synthetic financial PDFs into JSON a reviewer can trust — with every field **typed**, **validated**, and **traced to the page it came from**.

## One concrete run (`DOC-01`, bank statement)

| Step | Input or output | Owner |
|---|---|---|
| Ingest PDF | `DOC-01.pdf` (2-page synthetic bank statement) | Pipeline CLI |
| Profile & route | Each page profiled → cheapest reliable engine (`pdfplumber_layout` / PyMuPDF geometry) | Page router |
| Extract table | 12 transaction rows across pages 1–2, summary balances normalized | Table extractor |
| Reconcile | `opening + credits - debits == closing` and row-by-row running balance | Arithmetic guard |
| Structure | Strict Pydantic v2 `BankStatementFields` + exported JSON Schema (Draft 2020-12) | Schema layer |
| Verify receipt | Every non-null field carries `{page, quote, engine, verified, match_score}` checked on the cited page | Evidence verifier |
| Validate | Format (`IFSC`, ISO dates), arithmetic invariants, and cross-document rules | Validation layer |
| Score & queue | Calibrated confidence gates auto-accept vs human review queue vs reasoned rejection | Review router |
| Measure | Field precision/recall, citation coverage, review volume, escape rate, and cost per page incl. review time | Independent evaluator |

## Why a simple OCR script fails

- **F1 (`scanned_image_only`).** Pure raster PDFs yield `0` embedded characters from `get_text()`.
- **F2 (`broken_unicode_cmap`).** Corrupted font character maps return garbled mojibake strings that look non-empty yet carry wrong digits.
- **F3 (`multi_column_reading_order`).** Two-column pages read across columns, scrambling labels and amounts.
- **F4 (`borderless_or_split_table`).** Bank statements split across pages without gridlines drop rows or duplicate headers.
- **F5 (`rotated_skewed_low_dpi`).** Skewed, low-contrast scans degrade OCR confidence and flip digits.
- **F6 (`bilingual_indic_font`).** Mixed English/Hindi (Devanagari) and English/Bengali documents expose uneven OCR error rates and localized numerals (`०-९`, `০-৯`).
- **F7 (`merged_header_or_stamp_noise`).** Stamped/watermarked overlays and planted source mismatches require validation, not blind trust.

## Capstone batch (`MixedBatch-50`)

Fifty purely synthetic documents — **10 bank statements, 10 GST invoices, 10 salary slips, 10 insurance claims, and 10 account-opening forms** — with **10 bilingual documents** (5 Hindi/English and 5 Bengali/English). Every lab runs on a **CPU** using an OCR-plus-rules path with saved model outputs, so no GPU or API budget is required.

> Note: Video recordings will be uploaded later. All PDFs, labels, and saved model outputs in this repository are synthetic only (brand-neutral course outline; tools checked 29 Dec 2026).

## How to begin

Read [BUILD.md](BUILD.md#prerequisites-and-setup), activate a Python environment, run `python -m unittest discover -s tests -v` inside `project/`, and follow Modules 1–5 plus the Capstone in [code-along/](code-along/) or [implementation/README.md](implementation/README.md).
