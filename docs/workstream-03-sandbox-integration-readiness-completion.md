# Workstream 3 Completion - Live Integration Readiness (Sandbox + Mock-First)

Date: 2026-05-05

## Scope
Prepare HMRC/Open Banking integration scaffolds for safe staged activation:
- default mock/offline mode
- explicit sandbox/live opt-in modes
- environment-variable credential gating
- dry-run controls and live submission gate
- mock-first tests and sandbox opt-in test markers

## Delivered Artifacts
- Integration readiness module:
  - `src/uk_accounting/engine/integrations/readiness.py`
  - `src/uk_accounting/engine/integrations/__init__.py`
- HMRC readiness updates:
  - `src/uk_accounting/engine/hmrc/vat_integration.py`
- Open Banking readiness updates:
  - `src/uk_accounting/engine/automation/advanced.py`
- CLI updates:
  - `src/uk_accounting/cli/main.py`
- Deterministic mock fixture payload:
  - `tests/fixtures/open_banking/mock_transactions.json`
- Test updates/additions:
  - `tests/test_hmrc_vat_integration.py`
  - `tests/test_cli_hmrc_vat.py`
  - `tests/test_advanced_automation.py`
  - `tests/test_cli_advanced_automation.py`
  - `tests/test_integration_readiness.py`
  - `pytest.ini` marker registration
- Documentation updates:
  - `README.md`
  - `docs/hmrc-vat-integration.md`
  - `docs/advanced-automation.md`
  - `docs/testing-strategy.md`
  - `docs/integration-readiness-runbook.md`

## Behavior Summary
- Default integration mode remains `mock` for HMRC and Open Banking.
- `sandbox` and `live` require explicit opt-in mode selection.
- Missing sandbox/live credentials fail safely with actionable error messages.
- Credential values are not emitted; only `present`/`missing` state is returned.
- HMRC sandbox/live submission runs as dry-run unless explicitly executed.
- HMRC live submission additionally requires `UK_ACCOUNTING_HMRC_ALLOW_LIVE_SUBMISSION=1`.
- Open Banking readiness includes deterministic mock transaction payload output.

## Validation Evidence
- Focused tests:
  - `python -m pytest -q tests/test_hmrc_vat_integration.py tests/test_cli_hmrc_vat.py tests/test_advanced_automation.py tests/test_cli_advanced_automation.py tests/test_integration_readiness.py`
- Full tests:
  - `python -m pytest -q`
- Compile checks:
  - `python -m compileall src`
- Dependency audit:
  - `python -m pip_audit`

## Acceptance Criteria Check
- Default suite remains offline-safe (sandbox tests are opt-in and skipped by default).
- Sandbox/live flows are explicit opt-in and fail safely without credentials.
- No credential leakage in payloads/logs/artifacts.
- Integration behavior and rollback are documented in operator-safe runbooks.
