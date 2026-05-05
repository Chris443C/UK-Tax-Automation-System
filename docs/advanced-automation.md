# Advanced Automation

## Implemented Scaffolding
- Open banking readiness with mode-gated status checks (`mock` default, `sandbox`/`live` opt-in)
- Deterministic mock open banking transaction payload fixture output
- Deterministic sandbox payload mapping into normalized transaction import flow
- Amount-outlier anomaly scan with signal generation
- Smarter reference suggestion helper from similar transaction descriptions
- Accountant question-pack generation from open review cases

## CLI
```powershell
python -m uk_accounting automation-open-banking-status
python -m uk_accounting automation-open-banking-mock-transactions
python -m uk_accounting automation-open-banking-import --mode mock
python -m uk_accounting automation-anomaly-scan
python -m uk_accounting automation-reference-suggestions
python -m uk_accounting automation-question-pack
```

Sandbox mode example:
```powershell
$env:UK_ACCOUNTING_OPEN_BANKING_MODE = "sandbox"
$env:UK_ACCOUNTING_OPEN_BANKING_SANDBOX_CLIENT_ID = "sandbox-client-id"
$env:UK_ACCOUNTING_OPEN_BANKING_SANDBOX_CLIENT_SECRET = "sandbox-client-secret"
python -m uk_accounting automation-open-banking-status
python -m uk_accounting automation-open-banking-import --mode sandbox
```

## Scope Note
This phase provides deterministic automation scaffolding without enabling opaque or externalized decision-making defaults.
