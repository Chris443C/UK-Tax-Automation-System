# Backlog Item 12 Completion - Ingestion Quality Improvements

## Delivered
- Added bank/adaptation mapping presets for ingestion.
- Added support for split inflow/outflow amount columns.
- Added delimiter and multi-date-format parsing resilience.
- Added in-file and cross-import deduplication by fingerprint.
- Hardened CLI mapping validation to support adapter-based ingest paths.
- Added regression tests for adapter import, semicolon layouts, and dedup behavior.

## Files Changed
- `src/uk_accounting/engine/ingestion/csv_import.py`
- `src/uk_accounting/engine/ingestion/adapters.py`
- `src/uk_accounting/storage/repositories.py`
- `src/uk_accounting/cli/main.py`
- `tests/test_ingestion_quality.py`
- `tests/test_cli_negative_paths.py`
- `README.md`
- `docs/prioritized-build-backlog.md`
- `docs/IMPLEMENTATION_NOTES.md`
- `docs/ingestion-quality.md`

## Validation
- `python -m pytest -q tests/test_ingestion_quality.py tests/test_csv_import_and_query.py tests/test_cli_validation.py`
- `python -m pytest -q`
- `python -m compileall src migrations tests`
- `python -m pip_audit`

## Result
Backlog item 12 is complete. CSV ingestion is more resilient across bank layouts and duplicates while preserving deterministic import behavior.
