# Module 5: Multilingual and Metrics (Videos 8–9 · 56 min)

Overall accuracy hides uneven Indic OCR, and cheap API fees hide expensive manual review. This chapter measures **Hindi, Bengali, and English separately** and freezes the matching rules used for precision, recall, escape rate, and true cost per page.

## Files built in Stage 5

1. `data/matching_rules.md` — frozen matching rules (exact for IDs/dates/counts/enums, `±0.01` numeric tolerance, normalized token-sort fuzzy `>= 90` for names).
2. `data/language_samples.json` — controlled EN/HI/BN OCR sample pairs.
3. `docai/metrics.py`:
   - `fields_match()` applying `data/matching_rules.md`.
   - `compute_metrics()` returning overall, per-document-type, and per-field precision/recall/F1, citation coverage, review volume, escape rate, and `cost_per_page_incl_review_usd`.

*(Remember `docai/multilingual.py` was created in Stage 1 because `failures.py` uses `detect_script()`. Review `preprocess_scan()`, `char_error_rate()`, `word_error_rate()`, and `language_error_report()` here.)*

> Copy exact reference listings with `python build_stage.py 5 learner-docai`.

## Expected language error rates (`data/language_samples.json`)

| Language | Samples | CER | WER |
|---|---:|---:|---:|
| `en` | 3 | `0.0076` | `0.0588` |
| `hi` | 3 | `0.0476` | `0.1765` |
| `bn` | 3 | `0.0818` | `0.3750` |

## Self-check quiz

Answer `V8-Q1`, `V8-Q2`, `V9-Q1`, and `V9-Q2` in `project/data/question_bank.json`.
