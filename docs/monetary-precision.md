# Monetary Precision

## Precision Model
- Monetary input parsing uses Python `Decimal`.
- Active storage/query path includes exact integer minor units:
  - `amount_minor`
  - `balance_after_minor`
- Query output reconstructs decimal strings from minor units.

## Parsing Rules
- Supports:
  - plain decimals (`1234.56`)
  - thousands separators (`1,234.56`)
  - currency symbols (`£1,234.56`)
  - accounting negatives (`(250.75)`)
  - GBP prefix/suffix (`GBP100.00`, `100.00GBP`)
- Rejects invalid numeric strings.
- Rejects values with more than 2 decimal places for minor-unit conversion.

## Storage Behavior
- Migration `004_amount_minor_units.sql` adds minor-unit columns and backfills existing rows.
- Ingestion writes both:
  - canonical decimal string (`amount`, `balance_after`)
  - exact integer minor units (`amount_minor`, `balance_after_minor`)

## Query Behavior
- `list_transactions(...)` emits exact decimal strings derived from minor units.

## Test Coverage
- Decimal parsing edge cases
- Negative values
- Thousands separators and currency symbols
- Minor-unit conversion precision guard
- End-to-end import/query exactness verification
