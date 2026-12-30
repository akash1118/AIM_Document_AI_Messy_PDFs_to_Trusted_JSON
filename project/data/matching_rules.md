# Field Matching Rules (Frozen Before Capstone Evaluation)

All precision, recall, F1, citation coverage, review volume, and escape-rate metrics in `docai.metrics` and `docai.benchmark` apply these exact rules uniformly across every pipeline variant.

| Field Category | Examples | Matching Rule | Tolerance / Normalization |
|---|---|---|---|
| Identifiers & codes | `account_number`, `ifsc`, `invoice_number`, `gstin`, `pan`, `employee_id`, `policy_number`, `claim_id`, `application_id`, `bank_name` code | **Exact** | Trim whitespace, uppercase ASCII, remove internal spaces/hyphens only where specified (`account_number`, `ifsc`, `gstin`, `pan`). Devanagari/Bengali digits normalized to ASCII `0-9` first. |
| Dates | `statement_start`, `statement_end`, `invoice_date`, `due_date`, `pay_period`, `incident_date`, `dob` | **Exact (ISO-8601)** | Normalized to `YYYY-MM-DD` (or `YYYY-MM` for `pay_period`). |
| Monetary amounts | `opening_balance`, `closing_balance`, `total_credits`, `total_debits`, `subtotal`, `cgst`, `sgst`, `igst`, `grand_total`, `basic_pay`, `hra`, `allowances`, `gross_pay`, `pf_deduction`, `tds_deduction`, `total_deductions`, `net_pay`, `claimed_amount`, `approved_amount` | **Numeric tolerance** | Convert Devanagari/Bengali digits, strip currency symbols (`₹`, `Rs.`, `INR`), strip Indian/Western commas, parse `Dr`/parentheses as negative where applicable; match if `abs(pred - gold) <= 0.01`. |
| Free-text names & entities | `holder_name`, `vendor_name`, `buyer_name`, `employee_name`, `employer_name`, `claimant_name`, `applicant_name` | **Normalized fuzzy** | Unicode NFC normalize, lowercase, collapse whitespace, strip honorifics (`Mr.`, `Ms.`, `Mrs.`, `Shri`, `Smt.`) and trailing punctuation; match if normalized token-sort similarity `>= 90.0` (uses `rapidfuzz.fuzz.token_sort_ratio` when installed, else `difflib.SequenceMatcher` on sorted tokens). |
| Booleans / enums | `kyc_verified`, `consent_signed`, `claim_type`, `currency`, `document_language` | **Exact** | Case-insensitive match on canonical enum string or boolean value. |
| List / table counts | `transaction_count`, `line_item_count` | **Exact integer** | Exact equality on integer count. |

## Accounting Definitions

- **True Positive (TP):** Predicted field is non-null, gold field is non-null, and the value matches under the rule above.
- **False Positive (FP):** Predicted field is non-null, and either gold is null or the value does not match.
- **False Negative (FN):** Gold field is non-null, and either prediction is null/missing or the value does not match.
- **Note on wrong non-null values:** A wrong non-null prediction increments both FP (wrong emitted value) and FN (missed gold value), matching strict field-level extraction accounting.
- **Precision:** `TP / (TP + FP)` (1.0 when `TP + FP == 0`).
- **Recall:** `TP / (TP + FN)` (1.0 when `TP + FN == 0`).
- **Citation coverage:** `verified_non_null_fields / total_non_null_fields` (accepted or needs-review documents). Target: `>= 0.95` (95%).
- **Review volume:** Percentage of documents (and fields) routed to the human review queue (`needs_review` or `rejected` vs total docs).
- **Escape rate:** `auto_accepted_incorrect_fields / total_auto_accepted_fields` (errors that slipped past validation and confidence gates without being flagged for review).
- **Cost per page (incl. review time):** `(sum(engine_cost_usd) + sum(review_seconds / 3600 * reviewer_rate_usd)) / total_pages`.
