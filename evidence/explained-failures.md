# Ten Explained Failures (`MixedBatch-50`)

Capstone deliverable documenting ten concrete failures, anomalies, or rejections observed in the verified run (`evidence/report.json`), covering all major error classes taught across Videos 1–9.

| # | Doc ID | Type / Mode | Observed Issue | Detection Layer | Outcome | Fix / Follow-up |
|---:|---|---|---|---|---|---|
| 1 | `DOC-03` | Bank statement (`F1`) | Naive `PyMuPDF` returned `0` chars on both pages (pure rasterized scan). | `failure_mode_detected` / page profiler | Recovered by routing to OCR/VLM fallback | Route `chars < 30 && images > 0` away from plain text parsers. |
| 2 | `DOC-04` | Bank statement (`F2`) | Broken CMap emitted mojibake (`VBQWKHWLF EDQN`, `garble_score=1.0`). | `garble_score` check | Recovered by routing to visual/OCR read | Never trust non-empty string length alone; screen for garble. |
| 3 | `DOC-05` | Bank statement (`F3`) | Two-column layout triggers cross-column naive reading order. | Block x-coordinate detector | Fixed by column-aware block sort / layout parser | Sort left then right column blocks before extracting labeled lines. |
| 4 | `DOC-06` | Bank statement (`F1+F5`) | Skewed low-DPI scan misread `closing_balance` as `42525.51` vs gold `42515.51` (`+10.00`). | Arithmetic reconciliation + confidence gate | `needs_review` (escaped in `no_review_queue`) | Deskew/upscale scan and keep arithmetic checks + review gating on. |
| 5 | `DOC-09` | Bank statement (`F7`) | Printed closing balance `51450.38` disagrees with `opening + credits - debits = 50950.38` (`+500.00`). | `table_reconcile_failed` | `needs_review` | Hold for operations check; never overwrite source balances silently. |
| 6 | `DOC-15` | GST invoice (`F3`) | Extracted `gstin` truncated to `27AABCS0000A1Z` (14 chars, invalid format). | Layer 1 format rule (`RE_GSTIN`) | `needs_review` | Reject invalid tax IDs before ERP/GST posting. |
| 7 | `DOC-16` | GST invoice (`F1+F5`) | Hallucinated page-2 citation (`Grand Total: 999999.00`) on a 1-page PDF. | Evidence verifier (`invalid_page_number:2`) | `needs_review`, citation coverage `88.89%` | Require every non-null field to pass page-evidence verification. |
| 8 | `DOC-18` | GST invoice (`bn+en`, `F6`) | Printed `grand_total` off by `+100.00` relative to `subtotal + cgst + sgst`. | Layer 2 arithmetic rule | `needs_review` | Flag mismatched totals even when every digit is format-valid. |
| 9 | `DOC-28` | Salary slip (`bn+en`, `F6`) | Bengali-page OCR slipped one character in `employee_name` with low OCR confidence (`0.72`). | Confidence gate (`< 0.85`) | `needs_review` | Measure Bengali CER/WER separately; inspect low-confidence Indic names. |
| 10 | `DOC-46` | Account opening (`F1+F5`) | Corrupt unreadable scan cannot safely yield extracted fields. | Reasoned rejection gate | `rejected` (`unreadable_corrupt_scan_requires_rescan`) | Request clean rescan; never emit guessed KYC fields. |

*(Additional validation flags verified in the same batch: `DOC-29` salary slip net pay mismatch `-250.00`, `DOC-33` insurance claim amount slip `+500.00`, `DOC-38` `approved_amount > claimed_amount`, `DOC-45` invalid PAN format, and `DOC-49` `kyc_verified=NO`.)*
