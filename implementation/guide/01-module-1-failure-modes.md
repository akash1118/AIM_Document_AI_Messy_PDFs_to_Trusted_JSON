# Module 1: Failure Modes (Video 1 · 28 min)

Follow [code-along/01-failure-modes.md](../../code-along/01-failure-modes.md) to create Stage 1 files inside `implementation/learner-docai/` (or run `python ../../build_stage.py 1 .` from inside `learner-docai/`).

## Check & run

```bash
python ../check.py 1
python -m docai.failures DOC-03 DOC-04 DOC-05 DOC-07 DOC-08
```

Confirm all five failure signatures appear cleanly: `F1_scanned_image_only`, `F2_broken_unicode_cmap`, `F3_multi_column_reading_order`, `hi+en` (`DOC-07`), and `bn+en` (`DOC-08`).
