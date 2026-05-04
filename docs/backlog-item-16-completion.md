# Backlog Item 16 Completion - Payroll Support

## Delivered
- Added payroll table migration and ingestion workflow.
- Added PAYE/NIC evidence tracking with review-case creation for partial evidence.
- Added FPS/EPS reminder generation for period-based payroll obligations.
- Added payroll review summary helper.
- Added payroll CLI commands and focused tests.

## Files Changed
- `migrations/sql/005_payroll_support.sql`
- `src/uk_accounting/engine/payroll/__init__.py`
- `src/uk_accounting/engine/payroll/support.py`
- `src/uk_accounting/cli/main.py`
- `tests/test_payroll_support.py`
- `tests/test_cli_payroll_support.py`
- `README.md`
- `docs/prioritized-build-backlog.md`
- `docs/IMPLEMENTATION_NOTES.md`
- `docs/payroll-support.md`

## Validation
- `python -m pytest -q tests/test_payroll_support.py tests/test_cli_payroll_support.py`
- `python -m pytest -q`
- `python -m compileall src migrations tests`
- `python -m pip_audit`

## Result
Backlog item 16 is complete. Payroll intake, evidence tracking, reminder creation, and review summaries are now available offline.
