# Module 2: Engines & Tables (Videos 2–3 · 60 min)

Follow [code-along/02-engines-tables.md](../../code-along/02-engines-tables.md) to add `docai/engines.py` and `docai/tables.py` (or `python ../../build_stage.py 2 .`).

## Check & run

```bash
python ../check.py 2
python -m docai.engines DOC-03 --cpu-only
python -m docai.tables DOC-01
python -m docai.tables DOC-09
```

Confirm `DOC-01` reconciles (`diff: 0.0`) and `DOC-09` flags `diff: 500.0`.
