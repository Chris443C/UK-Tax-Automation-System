# Backlog Item 17 Completion - Sole Trader / MTD IT Mode

## Delivered
- Added sole-trader profile enablement flow.
- Added MTD IT ruleset metadata scaffold.
- Added quarterly and annual MTD IT update preparation outputs.
- Added CLI commands for mode enablement and update generation.
- Added focused unit/CLI tests.

## Files Changed
- `src/uk_accounting/engine/sole_trader/__init__.py`
- `src/uk_accounting/engine/sole_trader/mtd_it.py`
- `src/uk_accounting/cli/main.py`
- `tests/test_sole_trader_mtd_it.py`
- `tests/test_cli_sole_trader_mtd_it.py`
- `README.md`
- `docs/prioritized-build-backlog.md`
- `docs/IMPLEMENTATION_NOTES.md`
- `docs/sole-trader-mtd-it.md`

## Validation
- `python -m pytest -q tests/test_sole_trader_mtd_it.py tests/test_cli_sole_trader_mtd_it.py`
- `python -m pytest -q`
- `python -m compileall src migrations tests`
- `python -m pip_audit`

## Result
Backlog item 17 is complete. Sole-trader mode and MTD IT preparation workflows are available as local deterministic scaffolding.
