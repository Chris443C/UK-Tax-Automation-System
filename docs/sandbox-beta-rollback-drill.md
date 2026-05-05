# Sandbox Beta Rollback Drill

Date: 2026-05-05

## Objective
Validate that sandbox-oriented operations can be rolled back to safe offline defaults quickly and reproducibly.

## Preconditions
- Local workspace available.
- Latest migrations applied.
- No live credentials committed or persisted in repository artifacts.

## Rollback Steps
1. Unset integration mode and credential variables:
   - `UK_ACCOUNTING_HMRC_MODE`
   - `UK_ACCOUNTING_OPEN_BANKING_MODE`
   - all HMRC/Open Banking sandbox/live credential variables
   - all live gate variables
2. Explicitly set defaults:
   - `UK_ACCOUNTING_HMRC_MODE=mock`
   - `UK_ACCOUNTING_OPEN_BANKING_MODE=mock`
3. Re-run local health commands:
   - `python -m uk_accounting hmrc-vat-sync`
   - `python -m uk_accounting automation-open-banking-status`
4. Re-run default regression:
   - `python -m pytest -q`
5. Confirm integration health output shows no live operations:
   - `python -m uk_accounting dashboard-integrations`

## Validation Checks
- Commands succeed without sandbox/live credentials.
- Default regression remains green.
- Integration dashboard reports expected mock/offline behavior.
- No sensitive values appear in outputs.

## Failure Handling
- If rollback fails, switch to mock-only command set and stop sandbox/live execution.
- Capture integration run event IDs and open remediation issue.
