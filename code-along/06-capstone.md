# Capstone: `MixedBatch-50` to Trusted JSON (Video 10 · 42 min)

Wire every stage into one reproducible pipeline, run all **six paired ablation variants** across **50 synthetic documents (60 pages, 10 bilingual)**, explain **10 failures**, and verify the **7-criterion pass/fail rubric**.

## Files built in Stage 6

1. `data/gold/` — 50 independent ground-truth JSON records (never imported by runtime extraction code).
2. `data/saved_model_outputs/` — 50 deterministic saved OCR/VLM outputs for CPU-only labs.
3. `data/question_bank.json` — self-check quizzes across Videos 1–10 (70% pass target).
4. `docai/pipeline.py` — end-to-end pipeline + 6 paired variants + JSONL event traces + `review_queue.jsonl`.
5. `docai/benchmark.py` — independent evaluator, 7-criterion rubric checker, SHA-256 digests, and pinned environment report.
6. `tests/test_docai.py` — 14 offline CPU unit & capstone acceptance tests.

> Copy exact reference listings with `python build_stage.py 6 learner-docai`.

## Run & verify

```bash
python -m unittest discover -s tests -v
python -m docai.benchmark --out runs/bench
```

Expected:
- **14/14 tests OK**
- **Rubric passed: 7/7**
- `full_offline_cpu`: F1 `0.9914`, citation coverage `100.00%`, escape rate `0.00%`, cost/page `$0.05889`
- `full_with_saved_vlm`: F1 `0.9871`, citation coverage `99.78%`, escape rate `0.00%`, cost/page `$0.26146`
- `naive_baseline`: F1 `0.8206`, recall `0.6957`, citation coverage `0.00%`
- `no_review_queue`: escape rate `0.43%`

Review `evidence/explained-failures.md` for the ten explained failures and perform a clean-environment rerun from `requirements.txt` to complete Criterion 7.

## Self-check quiz

Answer `V10-Q1` and `V10-Q2` in `project/data/question_bank.json`.
