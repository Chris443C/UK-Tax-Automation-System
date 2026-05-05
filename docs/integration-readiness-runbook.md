# Integration Readiness Runbook (HMRC/Open Banking)

Date: 2026-05-05

## Purpose
Define safe staged activation for HMRC and Open Banking integrations while preserving mock-first local defaults.

## Integration Modes
- `mock` (default): offline-safe, no credentials required.
- `sandbox`: explicit opt-in, credentials required, dry-run submission behavior.
- `live`: explicit opt-in, credentials required, additional live-submission gate.

## Environment Variables
HMRC mode:
- `UK_ACCOUNTING_HMRC_MODE` = `mock|sandbox|live`
- `UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_ID`
- `UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_SECRET`
- `UK_ACCOUNTING_HMRC_LIVE_CLIENT_ID`
- `UK_ACCOUNTING_HMRC_LIVE_CLIENT_SECRET`
- `UK_ACCOUNTING_HMRC_ALLOW_LIVE_SYNC` (`1` to allow live sync workflow)
- `UK_ACCOUNTING_HMRC_ALLOW_LIVE_SUBMISSION` (`1` to allow live submission workflow)

Open Banking mode:
- `UK_ACCOUNTING_OPEN_BANKING_MODE` = `mock|sandbox|live`
- `UK_ACCOUNTING_OPEN_BANKING_SANDBOX_CLIENT_ID`
- `UK_ACCOUNTING_OPEN_BANKING_SANDBOX_CLIENT_SECRET`
- `UK_ACCOUNTING_OPEN_BANKING_LIVE_CLIENT_ID`
- `UK_ACCOUNTING_OPEN_BANKING_LIVE_CLIENT_SECRET`
- `UK_ACCOUNTING_OPEN_BANKING_ALLOW_LIVE_CONNECT` (`1` to allow live connector status handshake path)
- `UK_ACCOUNTING_OPEN_BANKING_ALLOW_LIVE_IMPORT` (`1` to allow live import workflow)

Sandbox test opt-in:
- `UK_ACCOUNTING_ENABLE_SANDBOX_TESTS=1`

## Missing-Credential Behavior
- Sandbox/live commands fail fast with actionable errors naming required environment variables.
- Credential values are never emitted; payloads expose only `present|missing` state.

## Operator Commands
HMRC sync:
```powershell
python -m uk_accounting hmrc-vat-sync --mode sandbox
```

HMRC sync records are mapped through the sandbox adapter into internal obligations with source:
- `hmrc_sandbox_adapter`

HMRC submission dry-run (default for sandbox/live):
```powershell
python -m uk_accounting hmrc-vat-submit --obligation-id hmrc-q1-2026 --submitted-by operator --confirm --mode sandbox
```

HMRC execute submission workflow:
```powershell
python -m uk_accounting hmrc-vat-submit --obligation-id hmrc-q1-2026 --submitted-by operator --confirm --mode sandbox --execute-submission
```

Open Banking status:
```powershell
python -m uk_accounting automation-open-banking-status
```

Open Banking deterministic mock transaction fixture:
```powershell
python -m uk_accounting automation-open-banking-mock-transactions
```

Open Banking deterministic import path:
```powershell
python -m uk_accounting automation-open-banking-import --mode mock
python -m uk_accounting automation-open-banking-import --mode sandbox
```

## Safety Controls
- Default mode remains `mock`.
- No default test path requires external credentials.
- Sandbox/live execution requires explicit mode opt-in and credential presence.
- Live HMRC sync requires explicit gate (`UK_ACCOUNTING_HMRC_ALLOW_LIVE_SYNC=1`).
- Live HMRC submission requires explicit gate (`UK_ACCOUNTING_HMRC_ALLOW_LIVE_SUBMISSION=1`).
- Live Open Banking connect/import paths require explicit allow gates.
- No secret values in logs/payloads/artifacts.
- Integration run events are recorded with redacted metadata only.
- Retry/backoff is bounded and deterministic.
- Idempotency safeguards prevent duplicate HMRC submissions.

## Rollback
To revert to offline-safe defaults:
1. Unset integration environment variables.
2. Set:
   - `UK_ACCOUNTING_HMRC_MODE=mock`
   - `UK_ACCOUNTING_OPEN_BANKING_MODE=mock`
3. Re-run:
   - `python -m pytest -q`

## Failure and Recovery Playbooks

### Playbook: Missing Credential Failure
Symptoms:
- CLI returns actionable missing environment variable error.

Recovery:
1. Confirm mode is intentionally `sandbox` or `live`.
2. Set required placeholder credentials in environment.
3. Re-run command and verify payload contains credential state only (`present`/`missing`).

### Playbook: Live Gate Blocked
Symptoms:
- Payload status `blocked` with gate-blocked reason.

Recovery:
1. Validate release approval before enabling any live gate variables.
2. Set only the minimum required live gate variable.
3. Re-run command and capture integration run event ID in release notes.

### Playbook: Adapter Runtime Failure
Symptoms:
- Integration flow returns failed status and failure classification.

Recovery:
1. Run `python -m uk_accounting dashboard-integrations`.
2. Capture failure classification and event IDs.
3. Re-run command once after checking local configuration.
4. If failure persists, switch mode to `mock`, continue operations offline, and open remediation issue.

### Playbook: Duplicate Submission Blocked
Symptoms:
- HMRC submit returns duplicate prevention reason.

Recovery:
1. Validate whether prior submission succeeded.
2. Inspect integration dashboard for the related idempotency key and run events.
3. Do not bypass duplicate safeguards; escalate for manual review if mismatch is suspected.
