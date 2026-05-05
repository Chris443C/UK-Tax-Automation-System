# Integration Observability

Date: 2026-05-05

## Scope
Operator-grade observability and safeguards for HMRC/Open Banking integration flows.

## Implemented Controls
- Integration run event logging table (`integration_run_event`)
  - timestamps
  - provider/operation/mode
  - status (`success`, `failed`, `blocked`)
  - attempt count and retry schedule
  - failure classification
  - redacted metadata
- Idempotency table (`integration_idempotency`)
  - operation-scoped idempotency keys
  - stored run result metadata
  - duplicate submission prevention for HMRC submit flow
- Deterministic bounded retries for sandbox adapter operations

## Failure Classification
- `configuration_error`
- `timeout_error`
- `adapter_error`
- `validation_error`
- `unknown_error`
- `gate_blocked`
- `duplicate_blocked`

## Dashboard/CLI
Integration health summary:
```powershell
python -m uk_accounting dashboard-integrations
```

## Security and Redaction
- No credential values are persisted in integration event records.
- Event messages are operational summaries only.
- Payload outputs expose credential state (`present`/`missing`) rather than values.

## Operational Notes
- Default mode remains `mock`.
- Sandbox/live paths are explicit opt-in.
- Live operations remain disabled by default unless explicit gates are enabled.
