# Short Recording Script: Run the Finished Project (`MixedBatch-50`)

A concise ~10-minute walkthrough showing the finished `project/` running end to end on a CPU. *(Videos will be uploaded later.)*

1. **Setup check (1 min):** `cd project` → `python -c "import pymupdf, pydantic, jsonschema, PIL; print('ready')"`
2. **Failure modes (2 min):** `python -m docai.failures DOC-03 DOC-04 DOC-05 DOC-07 DOC-08` — highlight `0` chars (`DOC-03`), `garble_score: 1.0` (`DOC-04`), two-col (`DOC-05`), `hi+en` (`DOC-07`), and `bn+en` (`DOC-08`).
3. **Routing & table reconciliation (2 min):** `python -m docai.engines DOC-03 --cpu-only`, `python -m docai.tables DOC-01`, `python -m docai.tables DOC-09`.
4. **Schemas & evidence (1 min):** `python -m docai.schemas` and open `evidence/sample-needs-review-citation.json` (`DOC-16` page-2 hallucination caught) and `evidence/sample-rejected.json` (`DOC-46` reasoned rejection).
5. **Tests & capstone benchmark (3 min):** `python -m unittest discover -s tests -v` (`14/14 OK`) and `python -m docai.benchmark --out runs/demo` (`7/7` rubric PASS).
6. **Close (1 min):** Open `evidence/VERIFICATION.md` and `evidence/explained-failures.md` to contrast `naive_baseline` (`0.6957` recall, `0.00%` citations) against `full_offline_cpu` and `full_with_saved_vlm`.
