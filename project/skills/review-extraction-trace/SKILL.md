---
name: review-extraction-trace
description: Diagnose a rejected, failed, escaped, or human-reviewed Document AI run using its JSONL trace.
---

1. Identify the document ID, document type, failure-mode tags, variant, outcome (`accepted`, `needs_review`, or `rejected`), and gold mismatch from `report.json`.
2. Open that variant's `trace.jsonl` and filter by `doc_id`.
3. Find the earliest event that explains the outcome: `failure_mode_detected`, `engine_routed`, `spend_cap_blocked`, `table_reconcile_failed`, `citation_rejected`, `validation_failed`, `routed_to_review`, or `document_rejected`. Cite the event name, page number, and rule ID.
4. Compare the same document in `full_with_saved_vlm` vs `naive_baseline` and `full_offline_cpu`. Check whether citation verification caught a hallucinated or wrong-page quote, and whether validation routed a bad field to review instead of letting it escape.
5. Check the `engine_call` and `review_estimated` events: report per-page engine cost, latency, `used_saved_output`, review seconds, and total cost per page including review time.
6. State the observed error class, root cause, and one concrete fix or limitation. For bilingual documents (Hindi/Bengali), always note the script and per-language CER/WER.
