# Backlog Item 07 Completion - Deterministic Matching Pipeline

## Delivered
- Implemented deterministic matching engine with confidence scoring based on:
  - amount
  - date and date window
  - reference
  - counterparty
- Added unresolved handling for:
  - low confidence
  - duplicate/near-tie candidates
- Persisted match outcomes and reason codes in `match_result`.
- Added unmatched transaction/document views.
- Added CLI commands for running and inspecting matching outputs.
- Added scenario-based tests including provenance checks.

## Files Changed
- `src/uk_accounting/engine/matching/__init__.py`
- `src/uk_accounting/engine/matching/pipeline.py`
- `src/uk_accounting/cli/main.py`
- `tests/test_matching_pipeline.py`
- `tests/test_cli_matching_commands.py`
- `README.md`
- `docs/prioritized-build-backlog.md`
- `docs/IMPLEMENTATION_NOTES.md`
- `docs/matching-pipeline.md`

## Validation
- `python -m pytest -q tests/test_matching_pipeline.py tests/test_cli_matching_commands.py`
- `python -m pytest -q`
- `python -m compileall src migrations tests`
- `python -m pip_audit`

## Result
Backlog item 07 is complete. Transactions and documents can now be matched deterministically, with unresolved cases surfaced for review.
