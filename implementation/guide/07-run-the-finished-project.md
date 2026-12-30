# Run the Finished Project

From `project/` (with your venv active):

```bash
python -m unittest discover -s tests -v
python -m docai.failures
python -m docai.engines DOC-03 --cpu-only
python -m docai.tables DOC-01
python -m docai.tables DOC-09
python -m docai.schemas
python -m docai.pipeline --variant full_offline_cpu --out runs/cpu
python -m docai.benchmark --out runs/bench
```

Optional overrides:
- `--doc DOC-16` on `docai.pipeline` to inspect a single document.
- `--reviewer-rate 25.0` on `docai.benchmark` to test cost-per-page sensitivity.
- `--spend-cap 0.01` on `docai.engines` to demonstrate spend-cap blocking.
