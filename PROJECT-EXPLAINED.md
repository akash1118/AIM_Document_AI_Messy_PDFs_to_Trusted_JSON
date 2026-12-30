# The project, explained in detail

This page explains `project/` end to end: what `MixedBatch-50` contains, what each pipeline stage does, how the six ablation variants differ, and how the capstone benchmark grades against the 7-criterion rubric.

## 1. The big picture

`project/docai/` processes **50 synthetic BFSI PDFs (60 pages, 10 bilingual)** into typed, validated, page-cited JSON (or a reasoned rejection), routes uncertain fields to a human review queue, and measures precision, recall, citation coverage, review volume, escape rate, and cost per page including review time.

Every lab runs on a **CPU** using deterministic rules plus saved model outputs (`data/saved_model_outputs/`), so no GPU or paid API key is required.

## 2. `MixedBatch-50`: composition and planted cases

| Document IDs | Type | Pages/doc | Bilingual (HI / BN) | Total docs |
|---|---|---:|---|---:|
| `DOC-01` – `DOC-10` | Bank statement | 2 | `DOC-07` (HI), `DOC-08` (BN) | 10 |
| `DOC-11` – `DOC-20` | GST invoice | 1 | `DOC-17` (HI), `DOC-18` (BN) | 10 |
| `DOC-21` – `DOC-30` | Salary slip | 1 | `DOC-27` (HI), `DOC-28` (BN) | 10 |
| `DOC-31` – `DOC-40` | Insurance claim | 1 | `DOC-37` (HI), `DOC-38` (BN) | 10 |
| `DOC-41` – `DOC-50` | Account-opening form | 1 | `DOC-47` (HI), `DOC-48` (BN) | 10 |
| **Total** | **5 BFSI types** | **60 pages** | **10 bilingual (5 HI + 5 BN)** | **50** |

Failure-mode distribution across each group of 10 (`offset = (idx - 1) % 10`):
- `0, 1`: clean digital layout (bank statements still test `F4` split multi-page borderless tables)
- `2`: `F1_scanned_image_only`
- `3`: `F2_broken_unicode_cmap`
- `4`: `F3_multi_column_reading_order`
- `5`: `F1_scanned_image_only` + `F5_rotated_skewed_low_dpi`
- `6`: `F6_bilingual_indic_font` (`hi+en`, Devanagari)
- `7`: `F6_bilingual_indic_font` (`bn+en`, Bengali)
- `8, 9`: `F7_merged_header_or_stamp_noise`

Planted real-world traps for validation, evidence verification, and review queues:
- `DOC-09`: bank statement printed closing balance off by `+500.00` (table reconciliation failure).
- `DOC-18`: GST invoice grand total off by `+100.00` (arithmetic mismatch).
- `DOC-29`: salary slip net pay off by `-250.00` (arithmetic mismatch).
- `DOC-38`: insurance claim `approved_amount > claimed_amount` by `+1500.00` (arithmetic rule violation).
- `DOC-49`: account-opening form with `kyc_verified = NO` (format/compliance flag).
- Saved-VLM imperfections: `DOC-06` (`closing_balance` +10.0), `DOC-15` (bad GSTIN format), `DOC-16` (hallucinated page-2 citation on `grand_total`), `DOC-28` (Bengali name slip), `DOC-33` (`claimed_amount` +500.0), `DOC-45` (bad PAN format), and `DOC-46` (reasoned rejection for unreadable corrupt scan).

## 3. What each file in `project/docai/` does

1. `dataset.py` — Deterministic synthetic PDF generator (`MixedBatch-50`), manifest, gold labels, saved model outputs, and controlled EN/HI/BN OCR samples.
2. `failures.py` — Naive `PyMuPDF` inspection reproducing `F1`–`F7`.
3. `engines.py` — Page profiler, cheapest-reliable-engine router, optional-package availability probe, `.env` loader, and `SpendTracker` hard spend cap.
4. `tables.py` — Multi-page borderless bank statement parser, Indian/Western/Indic currency parsing, and running-balance reconciliation.
5. `schemas.py` — Pydantic v2 models (`PageEvidence`, `EvidencedField`, 5 doc types, `DocumentResult`) + JSON Schema Draft 2020-12 export/validation.
6. `evidence.py` — Exact + fuzzy (`rapidfuzz` when installed, stdlib `difflib` fallback) quote verification on cited 1-indexed pages.
7. `validate.py` — Format (`GSTIN`, `PAN`, `IFSC`, ISO dates, KYC), arithmetic, and cross-document validators.
8. `review.py` — Calibrated confidence scoring, threshold gating, review-time estimation, and `review_queue.jsonl` writer.
9. `multilingual.py` — Unicode NFC, Devanagari/Bengali digit normalization, script detection, CPU scan preprocessing (Pillow), and Levenshtein CER/WER per language.
10. `metrics.py` — Frozen matching rules (`data/matching_rules.md`), field/doc-type precision/recall/F1, citation coverage, review volume, escape rate, and cost per page incl. review time.
11. `pipeline.py` — End-to-end CLI running all 6 ablation variants, JSONL tracing, and reasoned rejections.
12. `benchmark.py` — Independent gold evaluator, 7-criterion capstone pass/fail rubric checker, environment & SHA-256 digest recorder.

## 4. The six ablation variants

| Variant | What it isolates |
|---|---|
| `naive_baseline` | Naive `PyMuPDF` text extraction with no routing, evidence check, validation, or review queue |
| `routed_no_evidence` | Full routing + validation + review, with page-evidence checks disabled (shows `0%` citation coverage) |
| `no_validation` | Routing + evidence + review, with format/arithmetic/cross-doc validation disabled |
| `no_review_queue` | Routing + evidence + validation, with review gating disabled (exposes silent escape rate) |
| `full_offline_cpu` | Full OCR-plus-rules CPU path (`allow_vlm=False`) using saved OCR fallback when system binaries are absent |
| `full_with_saved_vlm` | Full pipeline with routed saved document-model outputs, spend tracking, evidence checks, validation, and review queue |
