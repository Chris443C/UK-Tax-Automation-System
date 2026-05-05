# Phase 2 Workstream 4 Review - Sandbox-Only Opt-In E2E Integration Smoke

## Scope
- Sandbox integration smoke runner script and marker-based test coverage.
- HMRC sandbox sync/dry-run and Open Banking sandbox handshake/import smoke execution path.
- Documentation for explicit enablement and deterministic outputs.

## Accuracy / Data Handling / Security Review
- Smoke path uses deterministic synthetic credentials and adapter fixtures.
- No live integration credentials or financial records are required.
- Runner enforces explicit opt-in and fails safely when not enabled.

## Auth / SoD Review
- Smoke execution requires explicit local operator enablement (`-EnableSandboxSmoke` or env flag).
- Existing mode gates for sandbox/live remain in effect.

## API / CLI / Dashboard Behavior
- Script executes existing CLI commands only; no direct DB mutation outside controlled integration commands.
- Integration dashboard output included in smoke summary for operator verification.

## Integration Mode Gates
- Sandbox mode explicitly set for smoke steps.
- Default local/full test runs do not execute integration smoke marker.

## Credential Handling and Redaction
- Uses placeholder/synthetic env values only.
- No credential values logged beyond controlled synthetic placeholders.

## Retry / Idempotency Safeguards
- Smoke path exercises existing retry/idempotency-enabled integration commands.
- No bypass mechanisms introduced.

## Test Evidence
- `python -m pytest -q tests/test_integration_sandbox_smoke.py tests/test_hmrc_vat_integration.py tests/test_open_banking_sandbox_adapter.py` (pass)
- `UK_ACCOUNTING_ENABLE_SANDBOX_SMOKE=1 python -m pytest -q -m integration_sandbox_smoke tests/test_integration_sandbox_smoke.py` (pass)
- `python -m pytest -q` (pass)
- `python -m compileall src` (pass)
- `python -m pip_audit` (pass)

## Findings
- Informational: integration smoke remains intentionally opt-in and excluded from default runs.

## Recommendations
- Immediate remediation:
  - none
- Next step:
  - proceed to Workstream 5 release hardening and runbook/checklist completion
- Hardening:
  - add optional scheduled CI workflow for integration smoke with synthetic credentials only

## Assumptions
- PowerShell runtime is available in environments where script smoke execution is required.
