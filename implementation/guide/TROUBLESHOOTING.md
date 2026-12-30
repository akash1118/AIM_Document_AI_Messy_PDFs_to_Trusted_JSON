# Troubleshooting

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'docai'` | Run `python -m docai.<module>` from inside `project/` or `implementation/learner-docai/`. |
| `ValueError: bad rotate value` in older PyMuPDF code | Use `morph=(point, pymupdf.Matrix(angle))` rather than non-90° `rotate=`. |
| `tesseract_ocr_unavailable_used_saved_output` | Expected on CPU machines without Tesseract `eng/hin/ben` installed; install Tesseract + language packs only if running live OCR. |
| `SpendCapExceeded` | Raised intentionally when a hosted call would exceed `--spend-cap` / `DOCAI_SPEND_CAP_USD`. Pass `--cpu-only` or raise the cap explicitly. |
| Windows PowerShell blocks venv activation | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate `.\.venv\Scripts\Activate.ps1`. |
| `file differs:` in `build_stage.py` | Save your draft elsewhere before copying reference files; `build_stage.py` refuses to overwrite edits. |
| Devanagari/Bengali characters render as boxes | Install a Unicode Indic font (`Nirmala UI` on Windows, `Noto Sans Devanagari`/`Noto Sans Bengali` on Linux/macOS). |
