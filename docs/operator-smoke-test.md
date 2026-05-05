# Operator Smoke Test

Date: 2026-05-05

## Purpose
Provide one reproducible local operator flow from setup to exports using synthetic fixtures only.

## Script
- `scripts/operator-smoke.ps1`

## Flow
1. Set isolated workspace and database path via:
   - `UK_ACCOUNTING_WORKSPACE`
   - `UK_ACCOUNTING_DB_PATH`
2. Run migrations.
3. Import synthetic CSV fixture `tests/fixtures/sample.csv`.
4. Ingest synthetic document fixtures from `tests/fixtures/documents/`.
5. Run deterministic matching pipeline.
6. Run categorisation and VAT summary.
7. Generate accountant export pack.

## Manual Run
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\operator-smoke.ps1
```

Custom workspace:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\operator-smoke.ps1 -WorkspacePath .\workspace\smoke-run
```

## Success Criteria
- Script exits with code `0`.
- `import_csv.normalized_inserted == 2`
- `intake_documents.registered == 2`
- `match_documents.matched == 0`
- `unmatched_transactions.count == 2`
- `unmatched_documents.count == 2`

## Expected Generated Files
- `<workspace>/05-deliverables/exports/transactions_export.csv`
- `<workspace>/05-deliverables/exports/vat_pack.json`
- `<workspace>/05-deliverables/exports/accountant_pack.json`
- `<workspace>/05-deliverables/exports/financial_overview.json`
- `<workspace>/05-deliverables/exports/unresolved_items.json`
- `<workspace>/05-deliverables/smoke_summary.json`

## CI-Safe Coverage
- `tests/test_operator_smoke_script.py` runs the script with a temporary workspace.
- No live external credentials are required.
- No live financial or private document data is used.
