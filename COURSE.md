# Document AI: Messy PDFs to Trusted JSON — Course Content

**Tagline** — Turn messy financial PDFs into JSON a reviewer can trust, with every field typed, validated and traced to the page it came from.  
**Category** — Video course · 5 hours · BFSI, Data Engineering, Operations.  
**Audience** — BFSI operations teams, data engineers, and analysts in lending, insurance, and accounts who process statements, invoices, salary slips, and claim forms.  
**Recorded runtime** — **300 minutes** (ten standalone episodes across 5 modules plus a graded capstone).  
**You need** — Python basics, comfort with JSON, and running a notebook. No machine-learning background. Every lab also runs on a CPU.  
**Course status** — Repo, synthetic data, code, scripts, and verified outputs are complete; **videos will be uploaded later**.  
**Meta** — Brand-neutral course outline · synthetic data only · tools checked 29 Dec 2026.

## What you will be able to do

1. Diagnose why OCR and simple extraction fail, and route each page to the cheapest engine that reads it reliably.
2. Design schema-first extraction where every field carries verified page evidence.
3. Validate with format, arithmetic, and cross-document rules, and route uncertain fields to a review queue.
4. Measure field precision and recall, citation coverage, review volume, and cost per page, review time included.

## The arc

| Videos | Phase | Focus |
|---|---|---|
| Videos 1–3 | Read the page | Failure modes, engine routing, tables that reconcile |
| Videos 4–5 | Structure and trace | Schemas, page evidence, citation checks |
| Videos 6–7 | Trust | Layered validation, confidence, review queues |
| Videos 8–9 | Scale and measure | Hindi, Bengali, bad scans, metrics |
| Video 10 | Ship it | 50 documents, one pipeline, an audit-ready report |

## Inside every video

Every standalone episode follows the same 8-beat structure:
1. Cold open with real stakes
2. One-sentence objective
3. Analogy and worked BFSI example
4. Hands-on demo with an error-and-recovery step
5. Your-turn exercise
6. Mistakes seen in production
7. 3 things to remember
8. Self-check quiz (feeds the question bank with a 70% pass target)

## The ten videos

| # | Title | Module | Runtime | Code-along chapter |
|---:|---|---|---:|---|
| 1 | Why your PDF pipeline lies: 7 failure modes | Failure modes | 28 min | [01-failure-modes.md](code-along/01-failure-modes.md) |
| 2 | Parsers, OCR or vision models, page by page | Engines | 30 min | [02-engines-tables.md](code-along/02-engines-tables.md) |
| 3 | Tables: bank statements that reconcile | Engines | 30 min | [02-engines-tables.md](code-along/02-engines-tables.md) |
| 4 | Schema first with Pydantic and JSON Schema | Schema and sources | 30 min | [03-schema-evidence.md](code-along/03-schema-evidence.md) |
| 5 | Every field needs a receipt: page evidence | Schema and sources | 28 min | [03-schema-evidence.md](code-along/03-schema-evidence.md) |
| 6 | Validation that catches real errors | Validation and review | 28 min | [04-validation-review.md](code-along/04-validation-review.md) |
| 7 | Confidence and review queues | Validation and review | 28 min | [04-validation-review.md](code-along/04-validation-review.md) |
| 8 | Hindi, Bengali and bad scans | Multilingual and metrics | 28 min | [05-multilingual-metrics.md](code-along/05-multilingual-metrics.md) |
| 9 | Measure it: precision, recall, cost per page | Multilingual and metrics | 28 min | [05-multilingual-metrics.md](code-along/05-multilingual-metrics.md) |
| 10 | Capstone: 50 messy documents to trusted JSON | Capstone | 42 min | [06-capstone.md](code-along/06-capstone.md) |
| | **Total** | **5 modules + Capstone** | **300 min** | |

## Capstone: `MixedBatch-50` to trusted JSON

Fifty synthetic documents: bank statements, GST invoices, salary slips, insurance claims, and account-opening forms — ten of them bilingual (5 Hindi/English, 5 Bengali/English). Targets are proposals confirmed before the build:

- Every document yields schema-valid JSON or a reasoned rejection, with **at least 95% of non-null fields carrying verified page evidence**.
- Precision and recall per field and document type, with written matching rules (`project/data/matching_rules.md`), review volume, and escape rate.
- Cost per page including review time, ten explained failures, and a clean-environment rerun from pinned versions.

## Labs and tools (brand-neutral)

- **Text and layout:** PyMuPDF, pdfplumber, and Docling.
- **OCR:** Tesseract (`eng`, `hin`, `ben`) and RapidOCR.
- **Optional document models:** A hosted document model with a spend cap, or an open VLM on a 16 GB GPU (CPU-first saved outputs provided for zero-budget labs).
- **Schema & matching:** Pydantic v2, JSON Schema, and rapidfuzz.

## Assessment and quality

- **Quizzes:** Self-check quizzes in every video feed [`project/data/question_bank.json`](project/data/question_bank.json) with a **70% pass target**.
- **Quality controls:** Synthetic data only, pinned versions, captions from the scripts.
- **Capstone rubric — seven-criterion pass/fail:**

| # | Criterion | Pass condition |
|---:|---|---|
| 1 | Schema validity / reasoned rejection | Every one of 50 docs outputs schema-valid JSON or a reasoned rejection |
| 2 | Verified page evidence | `>= 95%` of non-null fields carry verified page evidence |
| 3 | Granular extraction metrics | Precision and recall reported per field and per document type |
| 4 | Review & escape accounting | Review volume and escape rate reported with frozen matching rules |
| 5 | True unit economics | Cost per page calculated including human review time |
| 6 | Bilingual Indic coverage | All 10 bilingual Hindi/Bengali docs included with per-language CER/WER |
| 7 | Clean-environment reproducibility | Pinned versions, manifest/gold SHA-256 digests, and 10 explained failures |

## Risks planned for

| Risk | Mitigation |
|---|---|
| **Tools change fast** | Versions pinned in the README / `requirements.txt` and every page re-checked the week of recording. |
| **No GPU or API budget** | An OCR-plus-rules path runs every lab on a CPU, with saved model outputs. |
| **Uneven Bengali OCR** | Error rates measured per language; Bengali and Hindi packs tested on course samples. |
