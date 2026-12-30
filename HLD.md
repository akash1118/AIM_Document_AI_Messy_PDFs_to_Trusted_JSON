# High-Level Design

## Problem and scope

BFSI operations teams, data engineers, and analysts need structured JSON from messy financial PDFs without trusting raw parser or model output blindly. The pipeline processes `MixedBatch-50` (60 pages across 50 synthetic documents: statements, GST invoices, salary slips, insurance claims, and account-opening forms; 10 bilingual in Hindi or Bengali) and emits either **schema-valid JSON with verified page evidence** or a **reasoned rejection**.

## Requirements and acceptance

| ID | Requirement | Acceptance condition |
|---|---|---|
| R1 | Diagnose PDF failure modes | Reproduce and classify all 7 failure modes (`F1`–`F7`) on synthetic PDFs |
| R2 | Route pages cost-effectively | Profile each page and select the cheapest engine that reads it reliably; enforce a hard spend cap on hosted document-model calls |
| R3 | Reconcile statement tables | Extract multi-page borderless rows and verify `opening + credits - debits == closing` plus running balances |
| R4 | Schema-first extraction | Enforce Pydantic v2 + JSON Schema (Draft 2020-12) for all 5 document types; output schema-valid JSON or a reasoned rejection |
| R5 | Verified page evidence | Every non-null field carries a page number and quote checked against the source page; target `>= 95%` citation coverage |
| R6 | Layered validation | Run format, arithmetic, and cross-document checks across the batch |
| R7 | Confidence & review queues | Combine engine/OCR score, citation match, and rule status into calibrated confidence; route uncertain fields to a human review queue |
| R8 | Multilingual & measurement | Measure CER/WER separately for English, Hindi, and Bengali; compute precision, recall, citation coverage, review volume, escape rate, and cost per page including review time |
| R9 | CPU-first reproducibility | Run every lab on a CPU with pinned versions and saved model outputs; verify against independent gold labels in a clean environment |

## Architecture

```mermaid
flowchart LR
    PDF[MixedBatch-50 PDFs] --> P[Page Profiler and Router]
    P -->|clean digital| MUP[PyMuPDF text]
    P -->|tables / multi-col| PP[pdfplumber / layout sort]
    P -->|scans / Indic| OCR[Tesseract eng/hin/ben or RapidOCR]
    P -->|hard pages, spend-capped| VLM[Hosted doc model / open VLM or saved output]
    MUP --> X[Structured Extraction and Tables]
    PP --> X
    OCR --> X
    VLM --> X
    X --> S[Pydantic v2 and JSON Schema]
    S --> E[Page Evidence Verifier]
    E --> V[Format, Arithmetic, Cross-Doc Validation]
    V --> Q[Calibrated Confidence and Review Queue]
    Q --> OUT[Trusted JSON or Reasoned Rejection]
    Q --> REV[Human Review Queue JSONL]
    OUT --> EVAL[Independent Evaluator]
    GOLD[Independent Gold Labels] --> EVAL
    RULES[Frozen Matching Rules] --> EVAL
    EVAL --> REP[Audit-Ready Report and 7-Criterion Rubric]
```

## Operating and trust boundaries

- **Synthetic data only:** No real customer financial documents, PANs, GSTINs, bank statements, or claim records enter this repository.
- **Brand-neutral model boundary:** Optional hosted document models or open VLMs (on a 16 GB GPU) are configured via generic `.env` variables (`DOCAI_MODEL_API_KEY`, `DOCAI_MODEL_ENDPOINT`, `DOCAI_MODEL_NAME`). Every hosted call passes `SpendTracker` against `DOCAI_SPEND_CAP_USD`.
- **No GPU / no API budget path:** `DOCAI_ENGINE=offline_cpu` and `data/saved_model_outputs/` run all 10 videos' labs and the full `MixedBatch-50` capstone deterministically on a CPU.
- **Independent evaluator:** `data/gold/` and `data/matching_rules.md` are never imported by runtime extraction code; only `docai.benchmark` and tests read them.
- **Trace hygiene:** JSONL traces log event names, doc IDs, page numbers, rule IDs, costs, and review seconds — never API keys, raw prompts, or secret headers.

## Decisions and tradeoffs

| Decision | Rationale and consequence |
|---|---|
| Per-page routing instead of one global engine | Mixed PDFs combine clean digital pages and scanned pages; routing cuts cost without sacrificing recall on hard pages |
| CPU-first OCR-plus-rules + saved model outputs | Removes GPU/API cost barrier and keeps reruns deterministic; live model adapters remain optional |
| Pydantic v2 + JSON Schema Draft 2020-12 | Eliminates malformed output shapes; still requires validation and evidence checks for factual correctness |
| Verified page evidence (fuzzy + exact) | Catches hallucinated or wrong-page quotes; adds lightweight string matching per field |
| Three-layer validation (format, arithmetic, cross-doc) | Catches valid-format errors that silently corrupt downstream ledgers |
| Cost per page incl. review time | Reveals true economics when a cheap noisy engine floods human reviewers |
| Per-language CER/WER reporting | Prevents high English accuracy from masking uneven Bengali or Hindi OCR error rates |
