# Phase 2 Workstream 4 Completion - Sandbox-Only Opt-In E2E Integration Smoke

Date: 2026-05-05

## Scope
Add integration-level smoke coverage for HMRC and Open Banking sandbox adapter flows while keeping default suites unchanged/offline-safe.

## Delivered Changes
- Added opt-in smoke runner script:
  - `scripts/integration-sandbox-smoke.ps1`
- Added smoke tests:
  - `tests/test_integration_sandbox_smoke.py`
- Added marker registration:
  - `pytest.ini` marker `integration_sandbox_smoke`
- Added smoke documentation:
  - `docs/integration-sandbox-smoke.md`
- Updated docs:
  - `README.md`
  - `docs/testing-strategy.md`
  - `docs/next-implementation-phase-2.md`

## Acceptance Criteria Check
- Sandbox smoke runs only when explicitly enabled: satisfied.
- Default suite remains offline-safe: satisfied.
- Expected outputs are deterministic and documented: satisfied.

## Validation Evidence
- Focused tests:
  - `python -m pytest -q tests/test_integration_sandbox_smoke.py tests/test_hmrc_vat_integration.py tests/test_open_banking_sandbox_adapter.py`
  - `UK_ACCOUNTING_ENABLE_SANDBOX_SMOKE=1 python -m pytest -q -m integration_sandbox_smoke tests/test_integration_sandbox_smoke.py`
- Full tests:
  - `python -m pytest -q`
- Compile check:
  - `python -m compileall src`
- Dependency audit:
  - `python -m pip_audit`

## Deterministic Smoke Outcomes
- HMRC sandbox sync: `obligations_synced == 2`
- HMRC sandbox submit: dry-run (`submitted == false`, `dry_run == true`)
- Open Banking sandbox import: `normalized_inserted == 2`
- Summary artifact written:
  - `<workspace>/05-deliverables/sandbox_integration_smoke_summary.json`
