# Categorisation and VAT Treatment

## Rule Precedence
1. Counterparty rules
2. Keyword rules
3. Fallback (`uncategorised`, review-required)

Counterparty rules always override keyword rules when both match.

## Category Sources
- `counterparty_rule`
- `keyword_rule`
- `heuristic` (fallback)

## VAT Treatment Logic
- Deterministic mapping is attached to categorisation decisions.
- Supported outcomes include:
  - `standard_input`
  - `standard_output`
  - `outside_scope`
  - `mixed_review` (uncertain/fallback)

## Review Handling
- Fallback categorisation marks `review_status = required`.
- `mixed_review` VAT entries mark `review_required = 1`.

## Summary Outputs
- `vat-summary` aggregates per VAT treatment:
  - entry count
  - total net
  - total VAT
  - total gross
  - review-required count

## CLI Commands
```powershell
python -m uk_accounting categorise-vat
python -m uk_accounting vat-summary
```

## Test Coverage
- Counterparty rule match
- Keyword rule match
- Fallback category
- VAT treatment mapping
- Rule precedence
- Uncertain case review-required behavior
- VAT summary calculations
