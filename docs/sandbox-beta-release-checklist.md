# Sandbox Beta Release Checklist

Date: 2026-05-05

## Purpose
Provide a reproducible release checklist for sandbox-operational readiness.

## Pre-Release Validation
- [ ] `python -m pytest -q` passes.
- [ ] `python -m compileall src` passes.
- [ ] `python -m pip_audit` reports no known vulnerabilities.
- [ ] `python -m pytest -q -m sandbox_opt_in` passes with synthetic sandbox credentials.
- [ ] `python -m pytest -q -m integration_sandbox_smoke` passes with explicit smoke opt-in.

## Integration Safety Controls
- [ ] Default modes remain `mock`.
- [ ] Sandbox/live mode gates are explicit and documented.
- [ ] Live gates remain disabled by default.
- [ ] Credential redaction behavior verified (no values in logs/payloads).
- [ ] Idempotency duplicate-prevention path verified for HMRC submit.

## Operator Readiness
- [ ] Integration runbook reviewed (`docs/integration-readiness-runbook.md`).
- [ ] Integration observability guide reviewed (`docs/integration-observability.md`).
- [ ] Sandbox smoke guide reviewed (`docs/integration-sandbox-smoke.md`).
- [ ] Dashboard integration health command verified:
  - `python -m uk_accounting dashboard-integrations`

## Release Documentation
- [ ] Known limitations and guardrails section updated in README/runbooks.
- [ ] Rollback drill completed and recorded.
- [ ] Sandbox beta release notes drafted from template.

## Sign-Off
- [ ] Engineering sign-off
- [ ] QA sign-off
- [ ] Operations sign-off
