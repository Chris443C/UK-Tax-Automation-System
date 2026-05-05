# Phase 2 Workstream 3 Completion - Integration Observability and Retry Controls

Date: 2026-05-05

## Scope
Add operator-grade visibility and safe retry/idempotency controls for HMRC and Open Banking integration flows.

## Delivered Changes
- Added migration:
  - `migrations/sql/006_integration_observability.sql`
  - creates `integration_run_event` and `integration_idempotency`
- Added observability module:
  - `src/uk_accounting/engine/integrations/observability.py`
  - failure classification
  - deterministic retry/backoff execution helper
  - idempotency key generation/storage/fetch
  - run event logging
  - integration health summary
- Updated HMRC integration:
  - run-event logging for sync/submit outcomes
  - deterministic retry path for sandbox adapter sync
  - idempotency safeguard preventing duplicate submissions
  - live-gate and dry-run blocked events classified/auditable
- Updated Open Banking integration:
  - run-event logging for status/import flows
  - deterministic retry path for sandbox import/handshake operations
  - live-gate blocked events classified/auditable
- Added dashboard/CLI health surface:
  - `dashboard-integrations`
  - `integration_health_dashboard` in dashboard operations

## Acceptance Criteria Check
- Integration operations traceable and auditable: satisfied.
- Retries controlled and deterministic: satisfied.
- Duplicate submissions prevented by idempotency safeguards: satisfied.

## Validation Evidence
- Focused tests:
  - `python -m pytest -q tests/test_integration_observability.py tests/test_hmrc_vat_integration.py tests/test_open_banking_sandbox_adapter.py tests/test_integration_readiness.py tests/test_dashboards.py tests/test_cli_dashboards_rules.py tests/test_cli_hmrc_vat.py tests/test_cli_advanced_automation.py`
- Full tests:
  - `python -m pytest -q`
- Compile check:
  - `python -m compileall src`
- Dependency audit:
  - `python -m pip_audit`

## Documentation Updated
- `README.md`
- `docs/integration-readiness-runbook.md`
- `docs/integration-observability.md`
- `docs/testing-strategy.md`
- `docs/next-implementation-phase-2.md`
