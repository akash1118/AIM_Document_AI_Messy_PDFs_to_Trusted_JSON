# Low-Level Design

## Source layout and module mapping

| Stage / Module | Files | Key Interfaces |
|---|---|---|
| 1. Failure modes | `.gitignore`, `.env.example`, `requirements.txt`, `docai/__init__.py`, `docai/dataset.py`, `docai/failures.py`, `data/manifest.json`, `data/pdfs/` | `generate_dataset`, `load_manifest`, `garble_score`, `inspect_pdf_naive` |
| 2. Engines & tables | `docai/engines.py`, `docai/tables.py` | `SpendTracker`, `profile_page`, `route_page`, `extract_document_pages`, `parse_amount`, `reconcile_bank_statement` |
| 3. Schema & sources | `docai/schemas.py`, `docai/evidence.py`, `AGENTS.md`, `skills/review-extraction-trace/SKILL.md` | `PageEvidence`, `EvidencedField`, `DocumentResult`, `export_json_schemas`, `verify_document_evidence` |
| 4. Validation & review | `docai/validate.py`, `docai/review.py` | `validate_format`, `validate_arithmetic`, `validate_cross_document`, `score_field_confidence`, `assign_review_status` |
| 5. Multilingual & metrics | `docai/multilingual.py`, `docai/metrics.py`, `data/language_samples.json`, `data/matching_rules.md` | `normalize_digits`, `detect_script`, `preprocess_scan`, `language_error_report`, `fields_match`, `compute_metrics` |
| 6. Capstone | `docai/pipeline.py`, `docai/benchmark.py`, `data/gold/`, `data/saved_model_outputs/`, `data/question_bank.json`, `tests/test_docai.py` | `process_document`, `run_batch`, `evaluate_all`, `check_rubric` |

## Data contracts

### PageEvidence & EvidencedField (`docai/schemas.py`)

```json
{
  "value": 6372.0,
  "evidence": {
    "page": 1,
    "quote": "Grand Total: 6372.00",
    "engine": "vlm_or_hosted",
    "verified": true,
    "match_score": 100.0
  },
  "confidence": 0.96,
  "ocr_confidence": 0.96,
  "status": "accepted",
  "issues": []
}
```

### DocumentResult (`docai/schemas.py`)

Top-level envelope with `extra="forbid"`:
- `doc_id`, `doc_type` (enum of 5 BFSI types), `document_language`
- `outcome`: `"accepted" | "needs_review" | "rejected"`
- `rejection_reason`: populated when `outcome == "rejected"`
- `engine_summary`, `page_count`, `engine_cost_usd`, `review_seconds`
- `citation_coverage` (`0.0–1.0`), `document_confidence` (`0.0–1.0`)
- `validation_issues`: list of structured tags (`[table]`, `[citation]`, `[format]`, `[arithmetic]`, `[cross_doc]`)
- `fields`: typed `EvidencedField` mapping for the document type

## Engine routing & spend cap (`docai/engines.py`)

| Condition | Selected engine (`allow_vlm=True`) | CPU-only fallback (`allow_vlm=False`) | Nominal cost/page |
|---|---|---|---:|
| `chars < 30` and `images > 0` | `vlm_or_hosted` | `tesseract_ocr` | `$0.0120` / `$0.0012` |
| `garble_score >= 0.5` | `vlm_or_hosted` | `tesseract_ocr` | `$0.0120` / `$0.0012` |
| Script in `hi`, `hi+en`, `bn`, `bn+en`, `mixed` | `vlm_or_hosted` | `tesseract_ocr` | `$0.0120` / `$0.0012` |
| Table, two-column, or stamp hint | `pdfplumber_layout` | `pdfplumber_layout` | `$0.0005` |
| Clean digital text page | `pymupdf_text` | `pymupdf_text` | `$0.0001` |

`SpendTracker.reserve(amount)` raises `SpendCapExceeded` and emits `spend_cap_blocked` before any call that would push `spent_usd + amount_usd > cap_usd`.

## Validation layers (`docai/validate.py`)

1. **Format:** GSTIN regex, PAN regex, IFSC regex, ISO-8601 dates (`YYYY-MM-DD`, `YYYY-MM`), non-negative amounts (except closing balance), `kyc_verified` check.
2. **Arithmetic:**
   - Bank statement: `opening + credits - debits == closing` (±0.01) + row-by-row running balance continuity.
   - GST invoice: `subtotal + cgst + sgst == grand_total` (±0.01) and `cgst == sgst`.
   - Salary slip: `basic + hra + allowances == gross`, `pf + tds == total_deductions`, `gross - total_deductions == net_pay`.
   - Insurance claim: `approved_amount <= claimed_amount`.
3. **Cross-document:** PAN-to-name conflict checks and duplicate `invoice_number`, `claim_id`, or `application_id` detection across the batch.

## Confidence & review queue (`docai/review.py`)

- `score_field_confidence` starts from `ocr_confidence`, multiplies by `0.45` when page evidence is missing or unverified (or `0.75 + 0.25 * (match_score / 100)` when verified), and caps at `0.55` on any format, arithmetic, cross-document, or citation failure.
- Default auto-accept threshold: `0.85`.
- Any flagged/missing field or document-level validation issue sets `outcome = "needs_review"` and estimates human review time (`10s + 18s * flagged_fields`, or `45s` for rejected documents).

## Pipeline ablation variants (`docai/pipeline.py`)

| Variant | Route | Evidence check | Validation | Review queue | VLM/saved VLM |
|---|:-:|:-:|:-:|:-:|:-:|
| `naive_baseline` | off | off | off | off | off |
| `routed_no_evidence` | on | off | on | on | on |
| `no_validation` | on | on | off | on | on |
| `no_review_queue` | on | on | on | off | on |
| `full_offline_cpu` | on | on | on | on | off |
| `full_with_saved_vlm` | on | on | on | on | on |

## CLI contracts

| Command (from `project/`) | Output |
|---|---|
| `python -m docai.dataset` | Generates `MixedBatch-50` (50 PDFs, 60 pages, 10 bilingual, gold, saved model outputs) |
| `python -m docai.failures [DOC-ID ...]` | Naive PyMuPDF diagnostics reproducing failure modes `F1`–`F7` |
| `python -m docai.engines DOC-03 [--cpu-only]` | Page-by-page routing decision, engine cost, availability |
| `python -m docai.tables DOC-01` | Bank statement row extraction & arithmetic reconciliation |
| `python -m docai.schemas` | Exported JSON Schema summary for all 5 document types + envelope |
| `python -m docai.pipeline --variant full_offline_cpu --out runs/cpu` | Batch JSON outputs, `review_queue.jsonl`, `trace.jsonl` |
| `python -m docai.benchmark --out runs/bench` | Paired ablation metrics, language CER/WER, 7-criterion rubric, digests |
| `python -m unittest discover -s tests -v` | 14 offline CPU unit & capstone acceptance tests |

## Verification plan

- Unit checks cover `MixedBatch-50` composition, `F1`–`F6` naive detection, spend cap, page router, bank reconciliation, Indian/Bengali amount parsing, JSON Schema export, hallucinated citation rejection, format/arithmetic/cross-doc rules, script/digit normalization, per-language CER/WER, matching rules, and the 7-criterion rubric.
- Full clean-environment evaluation runs all 6 variants across all 50 documents (60 pages) and records SHA-256 digests of `manifest.json` and `data/gold/`.
