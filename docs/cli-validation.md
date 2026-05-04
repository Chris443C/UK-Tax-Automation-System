# CLI Validation

## Current Validation Rules

### `list-transactions --limit`
- `limit < 0`: rejected with actionable error.
- `limit = 0`: allowed and returns an empty bounded result set.
- `limit > 0`: bounded query execution.

### `import-csv` Mapping Validation
- Required mapping fields must be non-empty:
  - `booking_date`
  - `amount`
  - `currency`
- Blank required mappings are rejected.
- Duplicate mapped source columns are rejected.
- Mapped columns must exist in CSV headers.
- Missing CSV file fails with actionable error.

## Error Handling
- Validation failures return CLI exit code `2`.
- Error messages are emitted without stack traces for expected user-input failures.

## Tests
- Negative limit rejection
- Zero-limit behavior
- Positive-limit bounded results
- Missing/blank/invalid CSV mapping validation
- Actionable error text assertions
