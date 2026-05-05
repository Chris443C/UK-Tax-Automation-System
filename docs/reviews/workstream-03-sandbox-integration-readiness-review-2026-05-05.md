# Workstream 3 Review - Live Integration Readiness (Sandbox + Mock-First)

## Scope
- Integration mode and credential readiness controls for HMRC/Open Banking.
- HMRC sync/submission behavior gates.
- Open Banking handshake/status and deterministic mock payload support.
- CLI and test coverage for opt-in behavior and secure failure modes.

## Accuracy Review
- No core accounting import/query/precision logic changed.
- HMRC/Open Banking scaffolds remain deterministic and local-safe by default.
- Dry-run and submission-gate behavior is explicit and test-covered.

## Data Handling Review
- Credentials are environment-variable based only.
- Missing credentials fail with actionable errors naming required variable keys.
- Credential values are not emitted in payloads or logs.
- Tests use synthetic data and mock/stub integration payloads only.

## Auth / Separation of Duties
- Live submission gate requires explicit environment switch:
  - `UK_ACCOUNTING_HMRC_ALLOW_LIVE_SUBMISSION=1`
- Sandbox/live activation requires explicit mode opt-in.
- Default execution path remains non-submitting mock mode.

## API / CLI Behavior Review
- HMRC CLI supports mode override and controlled execute-submission path.
- Open Banking CLI exposes status checks and deterministic mock transactions.
- Error output remains actionable and safe (no secret value disclosure).

## Supply Chain / Dependency Review
- No new external dependencies introduced.
- `python -m pip_audit` executed and passed.

## Test Evidence
- `python -m pytest -q tests/test_hmrc_vat_integration.py tests/test_cli_hmrc_vat.py tests/test_advanced_automation.py tests/test_cli_advanced_automation.py tests/test_integration_readiness.py` (pass, sandbox opt-in tests skipped by default)
- `python -m pytest -q` (pass: `88 passed, 2 skipped`)
- `python -m compileall src` (pass)
- `python -m pip_audit` (pass)

## Findings
- Informational: sandbox integration success-path tests are intentionally gated behind `UK_ACCOUNTING_ENABLE_SANDBOX_TESTS=1`.
- Informational: live submission remains a controlled stub pathway and is blocked unless explicit gate env var is set.

## Recommendations
- Immediate remediation:
  - none
- Before-MVP remediation:
  - not applicable (MVP complete)
- Hardening:
  - add CI job variant that enables sandbox opt-in tests with synthetic credentials in a controlled non-production environment

## Assumptions
- Operators provide sandbox/live credentials only through environment variables.
- No direct live external service calls are required for default regression suite execution.
