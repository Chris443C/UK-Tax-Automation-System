# HMRC VAT Integration (Offline Scaffold)

## Scope
This phase provides an offline-safe scaffold for VAT obligation workflow without live HMRC credentials.

## Implemented
- Mock VAT obligation retrieval
- Obligation sync to `filing_obligation`
- VAT filing status view
- Controlled submission workflow requiring explicit confirmation
- Submission audit signal logging

## Commands
```powershell
python -m uk_accounting hmrc-vat-sync
python -m uk_accounting hmrc-vat-status
python -m uk_accounting hmrc-vat-submit --obligation-id hmrc-q1-2026 --submitted-by operator --confirm
```

## Safety Model
- No live HMRC API calls in default flow
- No credentials required for tests
- Submission is mock and auditable
