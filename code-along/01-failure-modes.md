# Module 1: Failure Modes (Video 1 · 28 min)

Why does a PDF pipeline silently lie? In this chapter you set up the CPU-first workspace, generate the synthetic `MixedBatch-50` corpus, and reproduce all 7 PDF failure modes (`F1`–`F7`) using naive `PyMuPDF` text extraction.

## Files built in Stage 1

1. `.gitignore` — keeps `.env`, `runs/`, `.venv/`, and caches out of Git.
2. `.env.example` — brand-neutral config template (`DOCAI_ENGINE=offline_cpu`, `DOCAI_SPEND_CAP_USD=1.00`, `DOCAI_REVIEWER_RATE_USD=18.00`).
3. `requirements.txt` — pinned core stack (`pymupdf==1.28.2`, `pydantic==2.10.4`, `jsonschema==4.26.0`, `pillow==12.3.0`).
4. `docai/__init__.py` — package metadata and `TOOLS_CHECKED_DATE = "2026-12-29"`.
5. `docai/multilingual.py` — Unicode NFC, Devanagari/Bengali digit normalization, script detection, CPU scan preprocessing, and CER/WER calculator (needed by Stage 1 script detection and expanded in Module 5).
6. `docai/dataset.py` — deterministic generator for `MixedBatch-50` (50 synthetic PDFs, 60 pages, 10 bilingual Hindi/Bengali docs, `manifest.json`, `language_samples.json`).
7. `docai/failures.py` — naive `PyMuPDF` page inspector diagnosing `F1`–`F7`.

> Complete exact source listings live in `project/` and can be copied stage-by-stage with `python build_stage.py 1 learner-docai`.

## Run & verify

```bash
python -m docai.dataset
python -m docai.failures DOC-03 DOC-04 DOC-05 DOC-07 DOC-08
```

Expected highlights:
- `DOC-03` (`F1_scanned_image_only`): `naive_chars: 0`, `images: 1`
- `DOC-04` (`F2_broken_unicode_cmap`): `garble_score: 1.0`, mojibake preview `VBQWKHWLF EDQN`
- `DOC-05` (`F3_multi_column_reading_order`): two-column block geometry flagged
- `DOC-07` (`F6_bilingual_indic_font`): `script: "hi+en"`
- `DOC-08` (`F6_bilingual_indic_font`): `script: "bn+en"`

## Self-check quiz

Answer `V1-Q1` and `V1-Q2` in `project/data/question_bank.json`.
