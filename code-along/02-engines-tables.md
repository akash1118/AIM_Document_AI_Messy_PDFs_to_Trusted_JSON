# Module 2: Engines & Tables (Videos 2–3 · 60 min)

In this chapter you replace naive single-engine parsing with a **page-by-page router** (`docai/engines.py`) and build a multi-page **bank statement extractor + reconciler** (`docai/tables.py`).

## Files built in Stage 2

1. `docai/engines.py`:
   - `load_env()` loads optional `.env` without overriding shell variables.
   - `engine_availability()` checks optional extras (`pdfplumber`, `Docling`, `RapidOCR`, `Tesseract`, `rapidfuzz`).
   - `SpendTracker` enforces a hard USD cap (`DOCAI_SPEND_CAP_USD`) before any hosted model call.
   - `profile_page()` + `route_page()` pick the cheapest reliable engine per page (`pymupdf_text`, `pdfplumber_layout`, `tesseract_ocr`, or `vlm_or_hosted`).
   - Falls back cleanly to saved OCR/VLM outputs when external binaries or GPU/API keys are absent.
2. `docai/tables.py`:
   - `parse_amount()` normalizes `₹`, `INR`, Indian/Western commas, `Dr`/`Cr`, parentheses negatives, and Indic digits.
   - `extract_statement_transactions()` captures rows across page breaks in borderless statements.
   - `reconcile_bank_statement()` checks `opening + credits - debits == closing` plus row-by-row running balances.

> Copy exact reference listings with `python build_stage.py 2 learner-docai`.

## Run & verify

```bash
python -m docai.engines DOC-03 --cpu-only
python -m docai.engines DOC-03
python -m docai.tables DOC-01
python -m docai.tables DOC-09
```

Expected highlights:
- `DOC-03 --cpu-only` routes both pages to `tesseract_ocr` (`$0.0024` total, saved-output fallback).
- `DOC-01` prints `"reconciled": true, "diff": 0.0` (12 rows).
- `DOC-09` prints `"reconciled": false, "diff": 500.0` (`summary_mismatch` and `row_closing_mismatch`).

## Self-check quiz

Answer `V2-Q1`, `V2-Q2`, `V3-Q1`, and `V3-Q2` in `project/data/question_bank.json`.
