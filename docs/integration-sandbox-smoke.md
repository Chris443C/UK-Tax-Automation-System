# Sandbox Integration Smoke

Date: 2026-05-05

## Purpose
Provide an opt-in integration smoke path for HMRC/Open Banking sandbox adapter behavior while keeping default test and CI paths offline-safe.

## Runner Script
- `scripts/integration-sandbox-smoke.ps1`

## Explicit Enablement
One of:
- pass `-EnableSandboxSmoke`
- set `UK_ACCOUNTING_ENABLE_SANDBOX_SMOKE=1`

Without explicit enablement, runner fails safely with an actionable error.

## Covered Flow
1. Apply migrations in isolated workspace.
2. HMRC sandbox sync.
3. HMRC sandbox submission dry-run (confirm set, execute flag not set).
4. Open Banking sandbox status handshake.
5. Open Banking sandbox import.
6. Integration dashboard summary readout.

## Deterministic Expected Outcomes
- `hmrc_sync.obligations_synced == 2`
- `hmrc_dry_run.submitted == false`
- `hmrc_dry_run.dry_run == true`
- `open_banking_import.normalized_inserted == 2`

## Output Artifact
- `<workspace>/05-deliverables/sandbox_integration_smoke_summary.json`

## Test Markers
- `integration_sandbox_smoke`:
  - disabled by default
  - run explicitly with:
    - `UK_ACCOUNTING_ENABLE_SANDBOX_SMOKE=1`
    - `python -m pytest -q -m integration_sandbox_smoke`

## Safety Controls
- Synthetic/non-sensitive test credentials only.
- No live external integration required.
- No credential value leakage in output payloads.
