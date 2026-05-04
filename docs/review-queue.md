# Review Queue Layer

## Purpose
Convert unresolved operational signals into actionable review cases with tracked lifecycle status.

## Case Sources
- Unmatched transactions
- Unmatched documents
- Unresolved/suggested match results
- Ledger entries marked `review_status = required`

## Case Fields
- `review_case_id`
- `entity_type`, `entity_id`
- `severity`
- `issue_type`
- `title`, `description`, `suggested_action`
- `status`, `owner`, `resolution_notes`, `resolved_at`

## Status Tracking
Supported statuses:
- `open`
- `in_progress`
- `resolved`
- `dismissed`

## Override Logging
Manual adjustments can be logged in `override_log` with:
- entity and field references
- old/new values
- operator identity
- reason and timestamp

## CLI Commands
```powershell
python -m uk_accounting refresh-review-queue
python -m uk_accounting list-review-cases
python -m uk_accounting update-review-case <review_case_id> --status in_progress
python -m uk_accounting log-override --entity-type transaction --entity-id txn_1 --field-name category --old-value uncategorised --new-value office_supplies --changed-by operator
```
