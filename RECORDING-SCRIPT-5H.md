# Full 5-Hour (300-Minute) Recording Script

> **Videos will be uploaded later.** Captions should be generated directly from these scripts. Every command below runs on a **CPU** using synthetic `MixedBatch-50` PDFs and saved model outputs (tools checked 29 Dec 2026).

---

## Video 1 — Why your PDF pipeline lies: 7 failure modes (28 min · Failure modes)

- **0–2 min · Cold open:** A lending team parses 100 PDF bank statements; scanned pages return empty strings without throwing an exception, silently approving incomplete income reviews.
- **2–3 min · Objective:** Reproduce and classify all 7 PDF failure modes (`F1`–`F7`) so you never mistake empty or garbled text for clean data.
- **3–8 min · Analogy & BFSI example:** A PDF is a *painting instruction sheet*, not a spreadsheet. Walk through `DOC-01` (clean split table), `DOC-03` (`F1` scan), `DOC-04` (`F2` broken CMap), `DOC-05` (`F3` two-col), `DOC-06` (`F5` skewed low-DPI), `DOC-07`/`DOC-08` (`F6` Hindi/Bengali), and `DOC-09` (`F7` stamped + balance mismatch).
- **8–19 min · Demo + error & recovery:**
  - **TYPE:** `docai/dataset.py`, `docai/failures.py` (Stage 1)
  - **RUN:** `python -m docai.failures DOC-03 DOC-04 DOC-05 DOC-07 DOC-08`
  - **ERROR→RECOVER:** Naive `get_text()` silently returns `0` chars on `DOC-03` and shifted mojibake (`VBQWKHWLF EDQN`) on `DOC-04`. Add image check + `garble_score()` to catch both explicitly.
  - **EXPECT:** `DOC-03` flagged `F1_scanned_image_only`; `DOC-04` flagged `garble_score: 1.0`; `DOC-07` detected `hi+en`; `DOC-08` detected `bn+en`.
- **19–22 min · Your turn:** Run `python -m docai.failures` and tag all failure modes detected across `DOC-01`–`DOC-09`.
- **22–24 min · Mistakes in production:** Checking `len(text) > 0` without screening for garbled CMap encodings; ignoring Indic matras during font extraction.
- **24–26 min · 3 things to remember:** (1) Silent wrong text beats crashes in danger. (2) Always inspect `chars`, `images`, `garble_score`, and `script`. (3) Keep real customer PDFs out of dev repos.
- **26–28 min · Quiz:** `V1-Q1`, `V1-Q2` in `project/data/question_bank.json`.

---

## Video 2 — Parsers, OCR or vision models, page by page (30 min · Engines)

- **0–2 min · Cold open:** Sending every page of a 50-page loan packet to a vision model multiplies bills 100× when 42 pages are born-digital text.
- **2–3 min · Objective:** Profile each page and route it to the cheapest engine that reads it reliably, with a hard spend cap on hosted model calls.
- **3–8 min · Analogy & BFSI example:** Hospital triage — don't book an MRI for a scraped knee. Map `PyMuPDF` → `pdfplumber`/`Docling` → `Tesseract (eng, hin, ben)` / `RapidOCR` → hosted doc model (spend-capped) or open VLM (16 GB GPU).
- **8–21 min · Demo + error & recovery:**
  - **TYPE:** `docai/engines.py`
  - **RUN:** `python -m docai.engines DOC-03 --cpu-only` then `python -m docai.engines DOC-03`
  - **ERROR→RECOVER:** Trigger `SpendCapExceeded` by passing `--spend-cap 0.01` on a 2-page scan (`$0.024` > `$0.01`). Recover by switching to `--cpu-only` using saved OCR outputs.
  - **EXPECT:** `tesseract_ocr` fallback at `$0.0024` total (`used_saved_output: true`); `spend_cap_blocked` prevents runaway API spend.
- **21–24 min · Your turn:** Profile `DOC-01` vs `DOC-03` vs `DOC-07` and compare total engine cost with and without `--cpu-only`.
- **24–26 min · Mistakes in production:** Routing whole *documents* instead of individual *pages*; deploying hosted model calls without a hard USD cap.
- **26–28 min · 3 things to remember:** (1) Route per page, not per file. (2) Enforce spend caps in code, not dashboards. (3) Keep saved model outputs for CPU-only reproducibility.
- **28–30 min · Quiz:** `V2-Q1`, `V2-Q2`.

---

## Video 3 — Tables: bank statements that reconcile (30 min · Engines)

- **0–2 min · Cold open:** An automated underwriting pipeline drops one debit row during a page break and overstates a borrower's monthly balance.
- **2–3 min · Objective:** Extract multi-page borderless bank statements and prove row integrity via arithmetic reconciliation.
- **3–8 min · Analogy & BFSI example:** Double-entry bookkeeping as a lie detector: `opening + credits - debits == closing`, plus running balance per row.
- **8–21 min · Demo + error & recovery:**
  - **TYPE:** `docai/tables.py`
  - **RUN:** `python -m docai.tables DOC-01` and `python -m docai.tables DOC-09`
  - **ERROR→RECOVER:** Show Indian/Western commas, `Dr`/`Cr`, parentheses negatives, and Bengali numerals breaking `float()` — recover using `parse_amount()`.
  - **EXPECT:** `DOC-01` `reconciled: true` (`diff: 0.0`); `DOC-09` `reconciled: false` (`diff: 500.0`).
- **21–24 min · Your turn:** Test `parse_amount("₹1,23,456.78")`, `parse_amount("(500.25)")`, `parse_amount("120.50 Dr")`, and `parse_amount("১২৩.৪৫")`.
- **24–26 min · Mistakes in production:** Ignoring repeated headers on page 2; accepting printed closing totals without summing rows.
- **26–28 min · 3 things to remember:** (1) Format-valid rows can still drop transactions. (2) Reconcile both summary totals and running balances. (3) Normalize `Dr`/parentheses/Indic digits before math.
- **28–30 min · Quiz:** `V3-Q1`, `V3-Q2`.

---

## Video 4 — Schema first with Pydantic and JSON Schema (30 min · Schema and sources)

- **0–2 min · Cold open:** Downstream ERP ingestion crashes overnight because an extraction returned `"Rs. 6,372"` as a string instead of a float.
- **2–3 min · Objective:** Define strict Pydantic v2 + JSON Schema (Draft 2020-12) contracts for all 5 document types so every output is schema-valid JSON or a reasoned rejection.
- **3–8 min · Analogy & BFSI example:** Shipping containers with standardized locks. Inspect `DocumentResult`, `EvidencedField[T]`, `PageEvidence`, and `extra="forbid"`.
- **8–21 min · Demo + error & recovery:**
  - **TYPE:** `docai/schemas.py`
  - **RUN:** `python -m docai.schemas`
  - **ERROR→RECOVER:** Pass an unexpected extra field into `DocumentResult.model_validate(...)` — rejected immediately by `extra="forbid"`. Emit a reasoned rejection (`outcome="rejected"`) for unreadable `DOC-46`.
  - **EXPECT:** JSON Schema exported cleanly for all 5 BFSI document types + `document_result`.
- **21–24 min · Your turn:** Add a constraint test checking `page >= 1` on `PageEvidence`.
- **24–26 min · Mistakes in production:** Writing prompts before defining schemas; emitting `{}` on failure instead of a reasoned rejection.
- **26–28 min · 3 things to remember:** (1) Schema guarantees shape, not truth. (2) Set `extra="forbid"` to block silent drift. (3) Always allow a reasoned rejection state.
- **28–30 min · Quiz:** `V4-Q1`, `V4-Q2`.

---

## Video 5 — Every field needs a receipt: page evidence (28 min · Schema and sources)

- **0–2 min · Cold open:** A reviewer asks "where did `999999.00` come from?" and the pipeline has no page citation or quote to show.
- **2–3 min · Objective:** Verify every non-null field's cited page and verbatim quote against actual extracted page text, targeting ≥ 95% citation coverage.
- **3–8 min · Analogy & BFSI example:** Expense reimbursement without a receipt gets held. Walk through `DOC-16` where a hallucinated page-2 quote fails verification on a 1-page PDF.
- **8–19 min · Demo + error & recovery:**
  - **TYPE:** `docai/evidence.py`, `AGENTS.md`, `skills/review-extraction-trace/SKILL.md`
  - **ERROR→RECOVER:** Run `verify_document_evidence` with a fake `page=2` citation → caught with `invalid_page_number:2` and `citation_coverage: 0.0`. Fix citation to actual page-1 text → `verified: true`.
  - **EXPECT:** `full_with_saved_vlm` achieves `99.78%` coverage; `routed_no_evidence` drops to `0.00%`.
- **19–22 min · Your turn:** Tune `min_score` (e.g. `80` vs `95`) and observe fuzzy match sensitivity.
- **22–24 min · Mistakes in production:** Trusting model-supplied page numbers without checking the page text; forgetting to normalize Indic digits before quote comparison.
- **24–26 min · 3 things to remember:** (1) Every non-null field needs a verified receipt. (2) Fuzzy matching (`rapidfuzz` / fallback) tolerates minor OCR whitespace without accepting fabricated quotes. (3) Target ≥ 95% citation coverage before automation.
- **26–28 min · Quiz:** `V5-Q1`, `V5-Q2`.

---

## Video 6 — Validation that catches real errors (28 min · Validation and review)

- **0–2 min · Cold open:** Every field on a GST invoice parses as valid floats — yet `subtotal + CGST + SGST` is off by ₹100.00.
- **2–3 min · Objective:** Stack three deterministic validation layers: format, arithmetic, and cross-document rules.
- **3–8 min · Analogy & BFSI example:** Airport security — ID check (format), bag weight/balance (arithmetic), watchlist across flights (cross-document). Show `DOC-15` (bad GSTIN), `DOC-18` (+100 mismatch), `DOC-29` (net pay -250), `DOC-38` (`approved > claimed`), `DOC-45` (bad PAN), and duplicate invoice numbers.
- **8–19 min · Demo + error & recovery:**
  - **TYPE:** `docai/validate.py`
  - **ERROR→RECOVER:** Run `no_validation` vs `full_with_saved_vlm` and inspect review volume drop (`62.0%` → `32.0%`), showing which errors went silently unnoticed.
  - **EXPECT:** All 3 layers fire structured `validation_failed` trace events.
- **19–22 min · Your turn:** Write a rule checking `statement_end >= statement_start`.
- **22–24 min · Mistakes in production:** Relying solely on regex format checks; skipping batch-level duplicate ID checks.
- **24–26 min · 3 things to remember:** (1) Format, arithmetic, and cross-doc catch orthogonal bugs. (2) Keep validation deterministic and testable. (3) Never patch source discrepancies silently — flag them.
- **26–28 min · Quiz:** `V6-Q1`, `V6-Q2`.

---

## Video 7 — Confidence and review queues (28 min · Validation and review)

- **0–2 min · Cold open:** A model reports `confidence: 0.99` on a misread digit — and without calibrated gating, it auto-posts straight into accounting.
- **2–3 min · Objective:** Build calibrated field confidence combining OCR score, citation match, and rule outcomes, then route uncertain fields to a prioritized human review queue.
- **3–8 min · Analogy & BFSI example:** Credit-risk triage desk — auto-accept clean files, send flagged fields with receipts to reviewers, reject corrupt scans.
- **8–19 min · Demo + error & recovery:**
  - **TYPE:** `docai/review.py`
  - **ERROR→RECOVER:** Run `no_review_queue` — expose **0.43% escape rate** (`DOC-06`, `DOC-33` slip into auto-accept). Re-enable review queue → escape rate drops to **0.00%**.
  - **EXPECT:** Prioritized `review_queue.jsonl` with `estimated_review_seconds` per flagged doc.
- **19–22 min · Your turn:** Sweep `AUTO_ACCEPT_THRESHOLD` (`0.75`, `0.85`, `0.95`) and compare review volume vs escape rate.
- **22–24 min · Mistakes in production:** Using raw LLM confidence uncalibrated; routing 100% of docs without tracking reviewer hours.
- **24–26 min · 3 things to remember:** (1) Calibrate confidence with deterministic evidence and rules. (2) Measure review volume and escape rate together. (3) Price every second of human review into cost per page.
- **26–28 min · Quiz:** `V7-Q1`, `V7-Q2`.

---

## Video 8 — Hindi, Bengali and bad scans (28 min · Multilingual and metrics)

- **0–2 min · Cold open:** An OCR pipeline brags about `98%` overall accuracy — while quietly mangling Bengali salary slips and account-opening forms.
- **2–3 min · Objective:** Preprocess noisy scans on a CPU, normalize Devanagari/Bengali digits, and measure CER/WER separately per language.
- **3–8 min · Analogy & BFSI example:** Walk through `DOC-07` (`hi+en`, Devanagari digits `४४९२१.६८`), `DOC-08` (`bn+en`, Bengali digits `৫১৮৮৩.০৫`), and the real PyMuPDF matra/conjunct extraction glitches visible in `evidence/sample-failures.json`.
- **8–19 min · Demo + error & recovery:**
  - **TYPE:** `docai/multilingual.py`, `data/language_samples.json`
  - **ERROR→RECOVER:** Pass `১২৩.৪৫` into naive `float()` (fails `ValueError`). Wrap with `normalize_digits()` → `123.45`.
  - **EXPECT:** Per-language error report: `en` CER `0.0076` / WER `0.0588`; `hi` CER `0.0476` / WER `0.1765`; `bn` CER `0.0818` / WER `0.3750`.
- **19–22 min · Your turn:** Inspect `preprocess_scan()` actions on a low-DPI rotated image.
- **22–24 min · Mistakes in production:** Hiding Bengali OCR errors inside English-heavy averages; stripping original Indic quotes instead of preserving them alongside normalized numeric values.
- **24–26 min · 3 things to remember:** (1) Always report CER/WER per language. (2) Normalize `०-९` and `০-৯` before arithmetic. (3) Test Hindi/Bengali Tesseract packs on real course samples before launch.
- **26–28 min · Quiz:** `V8-Q1`, `V8-Q2`.

---

## Video 9 — Measure it: precision, recall, cost per page (28 min · Multilingual and metrics)

- **0–2 min · Cold open:** Two vendors quote `$0.001/page` vs `$0.012/page` — until you add human review minutes and realize the "cheap" engine costs more per page.
- **2–3 min · Objective:** Freeze matching rules and compute field/doc-type precision, recall, F1, citation coverage, review volume, escape rate, and true cost per page including review time.
- **3–8 min · Analogy & BFSI example:** Explain `data/matching_rules.md` (exact vs ±0.01 numeric tolerance vs normalized fuzzy >= 90) and why wrong non-null values count as both FP and FN.
- **8–19 min · Demo + error & recovery:**
  - **TYPE:** `docai/metrics.py`, `data/matching_rules.md`
  - **ERROR→RECOVER:** Show why changing matching tolerance *after* seeing scores invalidates comparison — freeze `matching_rules.md` and hash `manifest.json` + `data/gold/`.
  - **EXPECT:** True cost formula verified: `naive_baseline` `$0.00010/page` (misses 30.4% recall) vs `full_offline_cpu` `$0.05889/page` vs `full_with_saved_vlm` `$0.26146/page`.
- **19–22 min · Your turn:** Re-run benchmark with `--reviewer-rate 8.0` and `--reviewer-rate 30.0` to observe sensitivity.
- **22–24 min · Mistakes in production:** Reporting only document accuracy (hiding field misses); leaving human review time out of cost per page.
- **24–26 min · 3 things to remember:** (1) Freeze matching rules before evaluating. (2) Precision/recall must be paired with citation coverage and escape rate. (3) Include reviewer minutes in every cost-per-page table.
- **26–28 min · Quiz:** `V9-Q1`, `V9-Q2`.

---

## Video 10 — Capstone: 50 messy documents to trusted JSON (42 min · Capstone)

- **0–3 min · Cold open:** Everything converges on `MixedBatch-50` — 50 messy financial PDFs, 60 pages, 10 bilingual Hindi/Bengali documents, zero hand-waving.
- **3–5 min · Objective:** Run the end-to-end pipeline, execute all 6 paired ablations, explain 10 concrete failures, and pass the 7-criterion pass/fail rubric from a clean environment.
- **5–12 min · Architecture walkthrough:** Review `HLD.md` flowchart and `MixedBatch-50` distribution across all 5 BFSI types.
- **12–28 min · Demo + error & recovery:**
  - **TYPE:** `docai/pipeline.py`, `docai/benchmark.py`, `tests/test_docai.py`
  - **RUN:** `python -m unittest discover -s tests -v` and `python -m docai.benchmark --out runs/bench`
  - **ERROR→RECOVER:** Diagnose `DOC-16` (wrong-page citation), `DOC-09` (reconciliation mismatch), and `DOC-46` (reasoned rejection) using `skills/review-extraction-trace/SKILL.md`.
  - **EXPECT:** **14/14 tests OK**, **7/7 rubric criteria PASS**, `50/50` schema-valid or reasoned rejection, `99.78%` verified page evidence (`full_with_saved_vlm`) / `100.00%` (`full_offline_cpu`), `0.00%` escape rate.
- **28–33 min · Your turn:** Create a fresh clean venv, rerun `docai.benchmark`, and compare SHA-256 digests and metrics against `evidence/VERIFICATION.md`.
- **33–36 min · Mistakes in production:** Evaluating on the same data used to tune thresholds; omitting failed/rejected docs from denominator counts.
- **36–39 min · 3 things to remember:** (1) Ship schema-valid JSON *or* a reasoned rejection. (2) Keep `gold/` isolated and versions pinned. (3) Explain ten real failures before declaring victory.
- **39–42 min · Quiz & wrap-up:** `V10-Q1`, `V10-Q2`, plus question-bank 70% pass target reminder.
