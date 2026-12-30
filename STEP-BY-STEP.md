# Document AI: Step-by-Step Study Guide

Follow this checklist from top to bottom. Each module follows the same loop: **Read → Type → Run → Check → Reflect**.

> Verified offline on a CPU on Python 3.13.1 (Windows 11) with `pymupdf 1.28.2`, `pydantic 2.10.4`, `jsonschema 4.26.0`, and `pillow 12.3.0`. Tools checked 29 Dec 2026.

## Part 0: Setup
- [ ] Read [README.md](README.md) and [PROJECT-BRIEF.md](PROJECT-BRIEF.md).
- [ ] Create and activate a virtual environment and install `project/requirements.txt`.
- [ ] Confirm `python -c "import pymupdf, pydantic, jsonschema, PIL; print('ready')"` prints `ready`.
- [ ] Create an empty `learner-docai/` folder (never edit `project/` directly).

## Module 1: Failure modes (Video 1 · 28 min)
- [ ] Read [COURSE.md](COURSE.md) (Video 1) and [code-along/01-failure-modes.md](code-along/01-failure-modes.md).
- [ ] Build Stage 1 files (`docai/dataset.py`, `docai/failures.py`, `docai/multilingual.py` stubs or full file).
- [ ] Run `python -m docai.failures` and inspect `DOC-03` (`0` chars), `DOC-04` (`garble_score=1.0`), `DOC-05` (two-column), `DOC-07` (`hi+en`), `DOC-08` (`bn+en`).
- [ ] Complete Video 1 quiz questions in `project/data/question_bank.json`.

## Module 2: Engines & tables (Videos 2–3 · 60 min)
- [ ] Read [code-along/02-engines-tables.md](code-along/02-engines-tables.md).
- [ ] Build `docai/engines.py` and `docai/tables.py`.
- [ ] Run `python -m docai.engines DOC-03 --cpu-only` and `python -m docai.engines DOC-03`.
- [ ] Run `python -m docai.tables DOC-01` (`reconciled: true`) and `python -m docai.tables DOC-09` (`diff: 500.0`).
- [ ] Complete Video 2 & Video 3 quiz questions.

## Module 3: Schema & sources (Videos 4–5 · 58 min)
- [ ] Read [code-along/03-schema-evidence.md](code-along/03-schema-evidence.md).
- [ ] Build `docai/schemas.py`, `docai/evidence.py`, `AGENTS.md`, and `skills/review-extraction-trace/SKILL.md`.
- [ ] Run `python -m docai.schemas` and verify all 5 document types + `document_result`.
- [ ] Complete Video 4 & Video 5 quiz questions.

## Module 4: Validation & review (Videos 6–7 · 56 min)
- [ ] Read [code-along/04-validation-review.md](code-along/04-validation-review.md).
- [ ] Build `docai/validate.py` and `docai/review.py`.
- [ ] Trace how `DOC-15` (bad GSTIN), `DOC-18` (invoice total mismatch), `DOC-45` (bad PAN), and `DOC-49` (KYC NO) route to `needs_review`.
- [ ] Complete Video 6 & Video 7 quiz questions.

## Module 5: Multilingual & metrics (Videos 8–9 · 56 min)
- [ ] Read [code-along/05-multilingual-metrics.md](code-along/05-multilingual-metrics.md).
- [ ] Build `docai/multilingual.py`, `docai/metrics.py`, `data/language_samples.json`, and `data/matching_rules.md`.
- [ ] Compare per-language CER/WER (`en` 0.0076 / 0.0588, `hi` 0.0476 / 0.1765, `bn` 0.0818 / 0.3750).
- [ ] Complete Video 8 & Video 9 quiz questions.

## Capstone: `MixedBatch-50` to trusted JSON (Video 10 · 42 min)
- [ ] Read [code-along/06-capstone.md](code-along/06-capstone.md).
- [ ] Build `docai/pipeline.py`, `docai/benchmark.py`, `tests/test_docai.py`, and copy `data/gold/` + `data/saved_model_outputs/`.
- [ ] Run `python -m unittest discover -s tests -v` — expect **14/14 OK**.
- [ ] Run `python -m docai.benchmark --out runs/bench` — expect **7/7 rubric criteria PASS**.
- [ ] Verify against [evidence/explained-failures.md](evidence/explained-failures.md) and confirm `>= 70%` on the full question bank.
