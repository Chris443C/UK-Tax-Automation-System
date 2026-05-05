# Phase 2 Workstream 3 Review - Integration Observability and Retry Controls

## Scope
- Integration observability schema and helper module.
- HMRC/Open Banking integration logging, retry, and idempotency behavior.
- Dashboard/CLI integration health surface.

## Accuracy / Data Handling / Security Review
- Run events capture operation metadata, status, attempts, and classification.
- Credential values are not persisted in event records.
- Payload-level credential visibility remains `present`/`missing` only.
- HMRC duplicate submit prevention enforced via idempotency key checks.

## Auth / SoD Review
- Existing sandbox/live mode gates retained.
- Live gate blocks are captured as auditable blocked events.
- No privilege escalation or bypass paths introduced.

## API / CLI / Dashboard Behavior
- Added `dashboard-integrations` for operator health visibility.
- Integration flows now emit auditable run event IDs and idempotency keys.
- Failure classes provide actionable operator triage signals.

## Integration Mode Gates
- `mock` remains default.
- Sandbox/live remain explicit opt-in.
- Live paths remain default-disabled behind allow gates.

## Credential Handling and Redaction
- Event messages are summary-level and credential-safe.
- No secret-like values in stored metadata payloads.
- Tests verify sensitive values are not leaked.

## Retry / Idempotency Safeguards
- Bounded deterministic retry schedule implemented.
- HMRC submit duplicate prevention implemented and tested.
- Sync/import observability includes attempt count and backoff schedule.

## Test Evidence
- `python -m pytest -q tests/test_integration_observability.py tests/test_hmrc_vat_integration.py tests/test_open_banking_sandbox_adapter.py tests/test_integration_readiness.py tests/test_dashboards.py tests/test_cli_dashboards_rules.py tests/test_cli_hmrc_vat.py tests/test_cli_advanced_automation.py` (pass)
- `python -m pytest -q` (pass)
- `python -m compileall src` (pass)
- `python -m pip_audit` (pass)

## Findings
- Informational: observability schema requires migration `006_integration_observability.sql` to be applied.

## Recommendations
- Immediate remediation:
  - none
- Next step:
  - implement Workstream 4 sandbox-only opt-in E2E integration smoke
- Hardening:
  - add alert thresholds over repeated failure classifications in future dashboard iteration

## Assumptions
- Database migrations are applied before executing integration observability commands.
