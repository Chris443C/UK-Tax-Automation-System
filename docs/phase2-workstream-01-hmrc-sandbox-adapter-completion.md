# Phase 2 Workstream 1 Completion - HMRC Sandbox Adapter Implementation

Date: 2026-05-05

## Scope
Replace HMRC sandbox sync stubs with a structured adapter flow while preserving:
- mock default mode
- dry-run-first submission behavior
- live mode gating and disabled-by-default safety posture

## Delivered Changes
- Added HMRC sandbox adapter abstraction:
  - `src/uk_accounting/engine/hmrc/sandbox_client.py`
  - `HMRCSandboxClient` protocol
  - `HMRCSandboxFetchRequest` request shape
  - deterministic request/response mapping via `map_hmrc_obligation`
  - offline-safe `StaticHMRCSandboxClient`
- Updated HMRC integration sync path:
  - `src/uk_accounting/engine/hmrc/vat_integration.py`
  - sandbox mode now routes through adapter client
  - live sync gate remains disabled by default unless `UK_ACCOUNTING_HMRC_ALLOW_LIVE_SYNC=1`
  - existing mock default behavior retained
  - dry-run-first submission behavior retained
- Added focused tests:
  - `tests/test_hmrc_sandbox_adapter.py`

## Acceptance Criteria Check
- Sandbox mode uses adapter path, not static stub: satisfied.
- Missing credentials fail safely with actionable errors: satisfied.
- Mock mode remains default and offline-safe: satisfied.
- No secret values leak in payloads/logs: satisfied by tests and credential-state-only output.

## Validation Evidence
- Focused tests:
  - `python -m pytest -q tests/test_hmrc_sandbox_adapter.py tests/test_hmrc_vat_integration.py tests/test_cli_hmrc_vat.py tests/test_integration_readiness.py`
- Full tests:
  - `python -m pytest -q`
- Compile check:
  - `python -m compileall src`
- Dependency audit:
  - `python -m pip_audit`

## Documentation Updated
- `README.md`
- `docs/hmrc-vat-integration.md`
- `docs/integration-readiness-runbook.md`
- `docs/next-implementation-phase-2.md`
