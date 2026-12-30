# Module 4: Validation and Review (Videos 6–7 · 56 min)

Schemas guarantee shape — **layered validation** and **calibrated review queues** build trust.

## Files built in Stage 4

1. `docai/validate.py`:
   - `validate_format()`: GSTIN, PAN, IFSC, ISO-8601 dates, `pay_period`, non-negative amounts, `kyc_verified`.
   - `validate_arithmetic()`: bank statement reconciliation, GST `subtotal + cgst + sgst == grand_total` and `cgst == sgst`, salary slip gross/deductions/net invariants, insurance `approved <= claimed`.
   - `validate_cross_document()`: batch-level PAN-to-name conflict checks and duplicate `invoice_number`, `claim_id`, and `application_id` checks.
2. `docai/review.py`:
   - `score_field_confidence()`: combines `ocr_confidence`, citation verification status/score, and hard validation failures (never trusting raw model self-confidence alone).
   - `assign_review_status()`: gates auto-accept (`>= 0.85` with zero issues) vs `needs_review` / `rejected`, estimating reviewer seconds (`10s + 18s * flagged_fields`, or `45s` for rejected docs).
   - `write_review_queue()`: writes prioritized `review_queue.jsonl`.

> Copy exact reference listings with `python build_stage.py 4 learner-docai`.

## Check

Run `python ../check.py 4` from inside `implementation/learner-docai/`.

## Self-check quiz

Answer `V6-Q1`, `V6-Q2`, `V7-Q1`, and `V7-Q2` in `project/data/question_bank.json`.
