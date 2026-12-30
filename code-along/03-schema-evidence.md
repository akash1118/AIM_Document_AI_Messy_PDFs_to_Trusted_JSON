# Module 3: Schema and Sources (Videos 4–5 · 58 min)

Every field must be **typed** and carry a **verified receipt** to the PDF page it came from.

## Files built in Stage 3

1. `docai/schemas.py`:
   - `PageEvidence` (`page >= 1`, `quote`, `engine`, `verified`, `match_score`)
   - `EvidencedField[T]` (`value`, `evidence`, `confidence`, `ocr_confidence`, `status`, `issues`)
   - Strict Pydantic v2 field models (`extra="forbid"`) for all 5 document types (`bank_statement`, `gst_invoice`, `salary_slip`, `insurance_claim`, `account_opening`)
   - `DocumentResult` yielding schema-valid JSON or a reasoned rejection (`outcome="rejected"`)
   - `export_json_schemas()` + `validate_against_schema()` (Pydantic v2 + JSON Schema Draft 2020-12)
2. `docai/evidence.py`:
   - `fuzzy_partial_ratio()` prefers `rapidfuzz` when installed and uses a stdlib sliding-window `difflib` fallback otherwise
   - `verify_field_evidence()` checks exact/fuzzy normalized quote match against the cited 1-indexed page (normalizing Devanagari/Bengali digits first)
   - `verify_document_evidence()` returns `citation_coverage` (capstone target: `>= 0.95`)
3. `AGENTS.md` and `skills/review-extraction-trace/SKILL.md` — lab rules and structured JSONL trace diagnosis procedure.

> Copy exact reference listings with `python build_stage.py 3 learner-docai`.

## Run & verify

```bash
python -m docai.schemas
```

Expected: prints JSON Schema titles and property lists for `document_result` and all 5 BFSI document types.

## Self-check quiz

Answer `V4-Q1`, `V4-Q2`, `V5-Q1`, and `V5-Q2` in `project/data/question_bank.json`.
