# Document AI: Messy PDFs to Trusted JSON

Turn messy financial PDFs into JSON a reviewer can trust, with every field **typed**, **validated**, and **traced to the page it came from**.

A brand-neutral, **300-minute** (5-hour) BFSI & Data Engineering video course built around **ten standalone episodes**, **5 modules**, and a graded **50-document synthetic capstone (`MixedBatch-50`)**. Every lab also runs on a **CPU** using an OCR-plus-rules path with saved model outputs.

> **Status:** Complete course repository, synthetic `MixedBatch-50` PDFs, modular Python pipeline, tests, scripts, and verified outputs are ready. **Recorded videos will be uploaded later.**  
> **Course outline metadata:** Brand-neutral · synthetic data only · tools checked 29 Dec 2026.

## Start here

- **Theory from zero:** [DOCUMENT-AI-THEORY.md](DOCUMENT-AI-THEORY.md)
- **Project overview & `MixedBatch-50`:** [PROJECT-BRIEF.md](PROJECT-BRIEF.md) and [PROJECT-EXPLAINED.md](PROJECT-EXPLAINED.md)
- **Beginner step-by-step build:** [implementation/README.md](implementation/README.md) (builds in `implementation/learner-docai` with `check.py` and `compare.py`, macOS and Windows commands)
- **Architecture & contracts:** [HLD.md](HLD.md) and [LLD.md](LLD.md)
- **Setup & shorter checklist:** [BUILD.md](BUILD.md) and [STEP-BY-STEP.md](STEP-BY-STEP.md)
- **300-minute recording plan & scripts:** [COURSE.md](COURSE.md), [VIDEO-SCRIPT.md](VIDEO-SCRIPT.md), [RECORDING-SCRIPT-5H.md](RECORDING-SCRIPT-5H.md), [RECORDING-SCRIPT-RUN-PROJECT.md](RECORDING-SCRIPT-RUN-PROJECT.md)
- **CPU-first walkthrough:** [WALKTHROUGH.md](WALKTHROUGH.md)
- **Verified results & 10 explained failures:** [evidence/VERIFICATION.md](evidence/VERIFICATION.md) and [evidence/explained-failures.md](evidence/explained-failures.md)

## Course Modules & Code-Along Chapters

| Chapter | Videos | Module | Runtime | Code you write |
|---|---|---|---:|---|
| [01 Failure modes](code-along/01-failure-modes.md) | 1 | Failure modes | 28 min | `MixedBatch-50` manifest/PDFs and naive `F1`–`F7` diagnostics |
| [02 Engines and tables](code-along/02-engines-tables.md) | 2–3 | Engines | 60 min | Page-by-page router, spend cap, multi-page bank statement reconciliation |
| [03 Schema and evidence](code-along/03-schema-evidence.md) | 4–5 | Schema and sources | 58 min | Pydantic v2 + JSON Schema contracts and page-evidence verification |
| [04 Validation and review](code-along/04-validation-review.md) | 6–7 | Validation and review | 56 min | Format, arithmetic & cross-doc rules, calibrated confidence, review queues |
| [05 Multilingual and metrics](code-along/05-multilingual-metrics.md) | 8–9 | Multilingual and metrics | 56 min | Hindi/Bengali normalization, per-language CER/WER, precision/recall/cost/page |
| [06 Capstone](code-along/06-capstone.md) | 10 | Capstone | 42 min | Full `MixedBatch-50` pipeline, 6 paired ablations, 7-criterion rubric & report |

## Pinned Versions (re-check the week of recording)

| Package / Tool | Role | Verified pin / status |
|---|---|---|
| Python | Runtime | `3.13.1` locally (`3.12+` supported) |
| `pymupdf` | PDF text, layout, rendering | `1.28.2` (verified) |
| `pydantic` | Schema-first v2 models | `2.10.4` (verified) |
| `jsonschema` | Draft 2020-12 validation | `4.26.0` (verified) |
| `pillow` | CPU scan preprocessing | `12.3.0` (verified) |
| `pdfplumber`, `docling` | Optional layout/table parsers | Optional — pin exact versions in a clean venv before recording |
| `Tesseract (eng, hin, ben)`, `RapidOCR` | Optional CPU OCR engines | Optional — saved outputs power offline CPU labs when absent |
| `rapidfuzz` | Optional fast fuzzy matching | Optional — stdlib `difflib` fallback included |
| Hosted doc model / open VLM (16 GB GPU) | Optional model path | Brand-neutral `.env` config + hard `DOCAI_SPEND_CAP_USD` cap |

## Quickstart (CPU-first, no GPU or API key required)

```bash
cd project
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m docai.failures
python -m docai.tables DOC-09
python -m docai.benchmark --out runs/bench
```

See [evidence/VERIFICATION.md](evidence/VERIFICATION.md) for verified metrics across all six variants (`naive_baseline` F1 `0.8206`, `0.00%` citations → `full_offline_cpu` F1 `0.9914`, `100.00%` citations, `0.00%` escape rate; `full_with_saved_vlm` passes **7/7** capstone rubric criteria).

## Repository Contents

- `project/` — finished reference Python package (`docai/`), `MixedBatch-50` synthetic PDFs, gold labels, saved model outputs, question bank, matching rules, and offline test suite
- `code-along/` — complete module-by-module code-along chapters (`01`–`06`)
- `implementation/` — beginner build workspace guides (`00`–`08`), `check.py`, and `compare.py`
- `evidence/` — verified benchmark JSON, traces, review queue, sample outputs, and 10 explained failures
- `docs/walkthrough/` — rendered terminal screenshots from the verified CPU-first run
- `build_stage.py` — copies one stage's exact reference files into a learner directory without overwriting edits
