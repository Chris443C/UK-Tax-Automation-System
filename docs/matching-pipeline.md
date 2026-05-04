# Matching Pipeline

## Objective
Deterministically match ingested documents to transactions and surface uncertain cases for review.

## Scoring Rules
Candidate confidence is built from explicit rule matches:
- `amount_exact`: +0.55
- `date_exact`: +0.25
- `date_window` (<= 3 days): +0.15
- `reference_match`: +0.15
- `counterparty_match`: +0.10

Confidence is capped at `1.0`.

## Decision Rules
- `>= 0.80` and no near tie: `matched`
- `>= 0.50` and `< 0.80`: `suggested` (review-required)
- `< 0.50`: `unresolved` (review-required)
- Near tie (top two within `0.05`): `unresolved` with `duplicate_candidates`

## Provenance
- Match records persist both `document_id` and `transaction_id`.
- Reason codes are stored in `match_result.reason_codes_json`.

## Unmatched Views
- Unmatched transactions: active transactions with no `matched` result.
- Unmatched documents: active documents with no `matched` result.

## CLI Commands
```powershell
python -m uk_accounting match-documents
python -m uk_accounting list-unmatched-transactions
python -m uk_accounting list-unmatched-documents
```

## Test Coverage
- Exact amount/date match
- Fuzzy date window match
- Counterparty/reference match
- Duplicate candidate unresolved handling
- Low-confidence unresolved handling
- Unmatched transaction view
- Unmatched document view
- Provenance persistence
