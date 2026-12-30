# Build the Document AI Pipeline From Scratch

Use the [code-along chapters](code-along/) for complete explanations. This guide gives the concise setup and verification checklist across **5 modules plus the capstone**.

Start from an empty learner folder (e.g. `learner-docai/`) outside `project/` and keep it through all six stages.

## Prerequisites and setup

Use Python 3.12+ (verified locally on Python 3.13.1) on macOS, Linux, or Windows. Every lab runs on a **CPU** — no GPU or API budget is required.

| Task | macOS or Linux | Windows PowerShell |
|---|---|---|
| Create environment | `python3 -m venv .venv` | `py -3.12 -m venv .venv` |
| Activate | `source .venv/bin/activate` | `.\.venv\Scripts\Activate.ps1` |
| Install core pins | `pip install -r project/requirements.txt` | `pip install -r project\requirements.txt` |
| Confirm imports | `python -c "import pymupdf, pydantic, jsonschema, PIL; print('ready')"` | `python -c "import pymupdf, pydantic, jsonschema, PIL; print('ready')"` |

**Optional API / VLM config:** Copy `project/.env.example` to `.env` only if testing a hosted document model (with `DOCAI_SPEND_CAP_USD`) or a local open VLM endpoint on a 16 GB GPU. Never commit `.env` or paste keys into traces, logs, or chats.

## Stage-by-stage build (using `build_stage.py` if needed)

`build_stage.py` refuses to overwrite any file you have modified.

| Stage | Module / Video | Command from repo root | Exit check (inside `learner-docai/`) |
|---:|---|---|---|
| 1 | Failure modes (Video 1) | `python build_stage.py 1 learner-docai` | `python -m docai.failures` |
| 2 | Engines & tables (Videos 2–3) | `python build_stage.py 2 learner-docai` | `python -m docai.engines DOC-03 --cpu-only` and `python -m docai.tables DOC-09` |
| 3 | Schema & sources (Videos 4–5) | `python build_stage.py 3 learner-docai` | `python -m docai.schemas` |
| 4 | Validation & review (Videos 6–7) | `python build_stage.py 4 learner-docai` | Verified via `check.py 4` |
| 5 | Multilingual & metrics (Videos 8–9) | `python build_stage.py 5 learner-docai` | Verified via `check.py 5` |
| 6 | Capstone (Video 10) | `python build_stage.py 6 learner-docai` | `python -m unittest discover -s tests -v` and `python -m docai.benchmark --out runs/bench` |

## Clean-environment capstone rerun

To satisfy Capstone Criterion 7, create a fresh venv, install `project/requirements.txt`, copy nothing from previous `runs/`, and run:

```bash
python -m unittest discover -s tests -v
python -m docai.benchmark --out runs/clean-rerun
```

Compare `manifest_sha256`, `gold_sha256`, variant metrics, and the `7/7` rubric against [evidence/VERIFICATION.md](evidence/VERIFICATION.md).
