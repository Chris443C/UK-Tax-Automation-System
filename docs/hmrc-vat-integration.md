# HMRC VAT Integration (Sandbox Readiness)

## Scope
This phase provides mock-first and sandbox-ready HMRC VAT workflow without requiring external credentials in default tests.

## Implemented
- Integration mode gating:
  - default `mock`
  - explicit `sandbox` and `live` opt-in
- Environment-variable credential model for sandbox/live modes
- Mock VAT obligation retrieval for default mode
- Sandbox stub obligation sync path with credential checks
- VAT filing status view
- Controlled submission workflow:
  - explicit `--confirm` required
  - sandbox/live dry-run default
  - live submission gate blocked unless explicitly enabled
- Submission audit signal logging

## Commands
```powershell
python -m uk_accounting hmrc-vat-sync
python -m uk_accounting hmrc-vat-status
python -m uk_accounting hmrc-vat-submit --obligation-id hmrc-q1-2026 --submitted-by operator --confirm
```

Sandbox opt-in:
```powershell
$env:UK_ACCOUNTING_HMRC_MODE = "sandbox"
$env:UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_ID = "sandbox-client-id"
$env:UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_SECRET = "sandbox-client-secret"
python -m uk_accounting hmrc-vat-sync --mode sandbox
python -m uk_accounting hmrc-vat-submit --obligation-id hmrc-q1-2026 --submitted-by operator --confirm --mode sandbox
```

## Safety Model
- No live HMRC API calls in default flow
- No credentials required for default tests
- Missing sandbox/live credentials fail with actionable errors
- Credential values are not logged or emitted
- Sandbox/live submission path defaults to dry-run unless explicitly executed
