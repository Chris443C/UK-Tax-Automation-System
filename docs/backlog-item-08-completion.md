# Backlog Item 08 Completion - Categorisation and VAT Treatment

## Delivered
- Added deterministic categorisation pipeline with:
  - counterparty rules
  - keyword rules
  - fallback category logic
- Enforced rule precedence (counterparty > keyword > fallback).
- Added VAT treatment mapping and VAT entry generation.
- Marked uncertain/fallback cases as review-required.
- Added VAT summary output aggregation.
- Added CLI commands for categorisation run and VAT summary reporting.
- Added focused tests for rule paths, precedence, and summary outputs.

## Files Changed
- `src/uk_accounting/engine/categorisation/__init__.py`
- `src/uk_accounting/engine/categorisation/vat.py`
- `src/uk_accounting/cli/main.py`
- `tests/test_categorisation_vat.py`
- `tests/test_cli_categorisation_vat.py`
- `README.md`
- `docs/prioritized-build-backlog.md`
- `docs/IMPLEMENTATION_NOTES.md`
- `docs/categorisation-and-vat.md`

## Validation
- `python -m pytest -q tests/test_categorisation_vat.py tests/test_cli_categorisation_vat.py`
- `python -m pytest -q`
- `python -m compileall src migrations tests`
- `python -m pip_audit`

## Result
Backlog item 08 is complete. Transactions now receive deterministic category/VAT outcomes or are flagged for review, with summary outputs available.
