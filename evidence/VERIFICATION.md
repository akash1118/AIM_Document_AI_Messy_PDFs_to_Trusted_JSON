# Verification Results

Verified offline on a CPU on **Python 3.13.1** (Windows 11) using pinned core libraries (`pymupdf 1.28.2`, `pydantic 2.10.4`, `jsonschema 4.26.0`, `pillow 12.3.0`). Optional external tools (`pdfplumber`, `docling`, `rapidocr-onnxruntime`, `pytesseract` / Tesseract `eng`/`hin`/`ben`, `rapidfuzz`) were **not** installed in this run, confirming the CPU-first saved-output fallback path.

## Digests & Dataset

- Dataset: `MixedBatch-50` (**50 synthetic documents, 60 pages, 10 bilingual** — 5 Hindi/English, 5 Bengali/English)
- `manifest_sha256`: `82b95adac10edc559c4da0f471204b584cdbd57b111aef96573667fbf89ec2e6`
- `gold_sha256`: `420aae8e19681b43c9a828fe208cb0b3a19d7a6c740fa2077eb6ebf91fdb609b`
- Tools checked date: `2026-12-29`
- Unit & acceptance tests: **14/14 passed** in `6.233s` (`python -m unittest discover -s tests -v`), zero warnings.

## Paired Ablation Benchmark (`MixedBatch-50`, reviewer rate \$18.00/hr)

| Variant | Precision | Recall | F1 | Citation coverage | Review volume | Escape rate | Cost/page (incl. review) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `naive_baseline` | 1.0000 | 0.6957 | 0.8206 | 0.00% | 0.0% | 0.00% | \$0.00010 |
| `routed_no_evidence` | 0.9957 | 0.9787 | 0.9871 | 0.00% | 62.0% | 0.00% | \$0.26146 |
| `no_validation` | 0.9957 | 0.9787 | 0.9871 | 99.78% | 32.0% | 0.00% | \$0.22346 |
| `no_review_queue` | 0.9957 | 0.9787 | 0.9871 | 99.78% | 2.0% | **0.43%** | \$0.00996 |
| `full_offline_cpu` | 1.0000 | 0.9830 | 0.9914 | 100.00% | 46.0% | 0.00% | \$0.05889 |
| `full_with_saved_vlm` | 0.9957 | 0.9787 | 0.9871 | 99.78% | 62.0% | 0.00% | \$0.26146 |

Key takeaways:
- **Naive baseline looks cheap (\$0.00010/page) yet silently loses 30.4% recall** (`0.6957` recall, `0.00%` citation coverage) by returning empty text on scans and garbled text on broken CMap PDFs.
- **Disabling the review queue (`no_review_queue`) produces a `0.43%` escape rate** — wrong extracted fields slip into auto-accept silently.
- **Disabling evidence verification (`routed_no_evidence`) drops citation coverage from `99.78%` to `0.00%`**, failing Capstone Criterion 2 (`>= 95%`).
- **Disabling validation (`no_validation`) cuts review volume from `62.0%` to `32.0%`**, silently skipping format, arithmetic, and bank-reconciliation flags (`DOC-09`, `DOC-18`, `DOC-29`, `DOC-38`, `DOC-49`).
- **True cost per page is dominated by review time**, not engine API fees: `full_offline_cpu` costs \$0.05889/page vs `full_with_saved_vlm` at \$0.26146/page under the configured thresholds.

## Per-Language OCR Error Rates (`project/data/language_samples.json`)

| Language | Samples | CER | WER |
|---|---:|---:|---:|
| `en` | 3 | 0.0076 | 0.0588 |
| `hi` | 3 | 0.0476 | 0.1765 |
| `bn` | 3 | 0.0818 | 0.3750 |

Bengali error rates are markedly higher than English and Hindi on the course sample set, validating Risk 3 (*Uneven Bengali OCR*).

## Capstone 7-Criterion Pass/Fail Rubric (`full_with_saved_vlm`)

| # | Criterion | Status | Observed |
|---:|---|---|---|
| 1 | Every document yields schema-valid JSON or a reasoned rejection | PASS | 50/50 schema-valid |
| 2 | At least 95% of non-null fields carry verified page evidence | PASS | 99.78% |
| 3 | Precision and recall reported per field and per document type | PASS | 5 doc types, 45 fields |
| 4 | Review volume and escape rate reported with frozen matching rules | PASS | review=62.0%, escape=0.00% |
| 5 | Cost per page calculated including human review time | PASS | \$0.26146/page |
| 6 | Bilingual Hindi/Bengali coverage with per-language error rates | PASS | 10/10 bilingual docs |
| 7 | Clean-environment reproducibility metadata (pinned versions + digests) | PASS | PyMuPDF 1.28.2, Pydantic 2.10.4, jsonschema 4.26.0 |

## Evidence Files

- [report.json](report.json) — full machine-readable evaluation across all 6 variants, per-field/per-doc-type metrics, language CER/WER, rubric, and digests.
- [explained-failures.md](explained-failures.md) — 10 concrete explained failures/anomalies with root cause and rule ID.
- [sample-failures.json](sample-failures.json) — naive `PyMuPDF` inspection of `DOC-01`, `DOC-03`–`DOC-09`.
- [sample-routing-cpu.json](sample-routing-cpu.json) & [sample-routing-vlm.json](sample-routing-vlm.json) — page routing comparison on `DOC-03`.
- [sample-bank-reconcile-ok.json](sample-bank-reconcile-ok.json) & [sample-bank-reconcile-fail.json](sample-bank-reconcile-fail.json) — `DOC-01` pass vs `DOC-09` `+500.00` mismatch.
- [sample-accepted.json](sample-accepted.json), [sample-needs-review-citation.json](sample-needs-review-citation.json), [sample-needs-review-arithmetic.json](sample-needs-review-arithmetic.json), [sample-rejected.json](sample-rejected.json).
- [review-queue.jsonl](review-queue.jsonl), [trace-full-mixedbatch50.jsonl](trace-full-mixedbatch50.jsonl), [trace-no-review-queue.jsonl](trace-no-review-queue.jsonl).

## Limitations

All PDFs, OCR errors, and saved VLM outputs are synthetic. Nominal engine costs (`$0.0001`–`$0.0120`/page) and reviewer rate (`$18.00`/hr) are illustrative teaching defaults; replace them with live quotes and measured review times for real deployments. Optional engines (`pdfplumber`, `Docling`, `RapidOCR`, `Tesseract eng/hin/ben`, `rapidfuzz`) should be installed in a clean venv and pinned the week of recording.
