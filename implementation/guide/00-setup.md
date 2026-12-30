# Step 0: Setup (CPU-First)

You need Python 3.12+ (verified locally on Python 3.13.1), VS Code, and zero GPU or API budget.

## Create environment & workspace

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r project/requirements.txt
mkdir -p implementation/learner-docai
```

**Windows (PowerShell):**
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r project\requirements.txt
New-Item -ItemType Directory -Force -Path implementation\learner-docai
```

## Verify imports

```bash
python -c "import pymupdf, pydantic, jsonschema, PIL; print('ready')"
```

Never edit `project/` directly — work inside `implementation/learner-docai/`.
