# Commands: macOS/Linux vs Windows PowerShell

| Task | macOS / Linux (`zsh`/`bash`) | Windows (`PowerShell`) |
|---|---|---|
| Create venv | `python3 -m venv .venv` | `py -3.12 -m venv .venv` |
| Activate venv | `source .venv/bin/activate` | `.\.venv\Scripts\Activate.ps1` |
| Install pins | `pip install -r project/requirements.txt` | `pip install -r project\requirements.txt` |
| Copy `.env` | `cp .env.example .env` | `Copy-Item .env.example .env` |
| Copy stage 1 | `python build_stage.py 1 learner-docai` | `python build_stage.py 1 learner-docai` |
| Check stage 1 | `python ../check.py 1` | `python ..\check.py 1` |
| Compare build | `python ../compare.py` | `python ..\compare.py` |
| Run unit tests | `python -m unittest discover -s tests -v` | `python -m unittest discover -s tests -v` |
| Run benchmark | `python -m docai.benchmark --out runs/bench` | `python -m docai.benchmark --out runs\bench` |
