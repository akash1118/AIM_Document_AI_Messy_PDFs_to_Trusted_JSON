# Document AI: CPU-First Walkthrough, Step by Step

Every module in this course was executed end to end on a **CPU** (Python 3.13.1, Windows 11, no GPU and no API calls). Terminal images in `docs/walkthrough/` are rendered directly from the verified run outputs.

## Part 0: Environment check

```powershell
cd project
python -c "import pymupdf, pydantic, jsonschema, PIL; print('ready', pymupdf.__version__, pydantic.__version__, jsonschema.__version__)"
```

![Terminal: Part 0 setup check](docs/walkthrough/0-setup.png)

## Module 1: Reproduce failure modes (`F1`–`F7`)

```powershell
python -m docai.failures DOC-03 DOC-04 DOC-05 DOC-07 DOC-08
```

- `DOC-03` returns `naive_chars: 0` (`F1_scanned_image_only`).
- `DOC-04` returns mojibake with `garble_score: 1.0` (`F2_broken_unicode_cmap`).
- `DOC-05` flags `F3_multi_column_reading_order`.
- `DOC-07` detects `script: "hi+en"` and `DOC-08` detects `script: "bn+en"` (`F6_bilingual_indic_font`).

![Terminal: Module 1 failure modes](docs/walkthrough/1-failure-modes.png)

## Module 2: Route pages & reconcile bank statements

```powershell
python -m docai.engines DOC-03 --cpu-only
python -m docai.tables DOC-01
python -m docai.tables DOC-09
```

- `DOC-03 --cpu-only` routes both scanned pages to `tesseract_ocr` and gracefully uses saved OCR outputs (`$0.0024` total).
- `DOC-01` reconciles cleanly (`diff: 0.0`, 12 rows across 2 pages).
- `DOC-09` catches the planted closing-balance discrepancy (`diff: 500.0`).

![Terminal: Module 2 routing and reconciliation](docs/walkthrough/2-engines-tables.png)

## Module 3: Schemas & verified page evidence

```powershell
python -m docai.schemas
```

Inspect [evidence/sample-needs-review-citation.json](evidence/sample-needs-review-citation.json): on `DOC-16`, `grand_total` cited page `2` of a 1-page PDF and was rejected (`citation_coverage: 0.8889`).

![Terminal: Module 3 schemas and citation check](docs/walkthrough/3-schema-evidence.png)

## Module 4 & 5: Validation, review queues, multilingual CER/WER

Inspect [evidence/review-queue.jsonl](evidence/review-queue.jsonl) and [evidence/report.json](evidence/report.json):
- `en`: CER `0.0076`, WER `0.0588`
- `hi`: CER `0.0476`, WER `0.1765`
- `bn`: CER `0.0818`, WER `0.3750`

## Capstone: `MixedBatch-50` benchmark & 7/7 rubric

```powershell
python -m unittest discover -s tests -v
python -m docai.benchmark --out runs/bench
```

- All **14/14** offline tests pass.
- All **7/7** capstone rubric criteria pass (`50/50` schema-valid or reasoned rejection, `99.78%` verified page evidence, `0.00%` escape rate with review queue on vs `0.43%` when disabled).

![Terminal: Capstone benchmark and 7/7 rubric](docs/walkthrough/4-capstone-benchmark.png)
