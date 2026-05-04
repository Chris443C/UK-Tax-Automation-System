# Payroll Support

## Implemented Features
- Payroll CSV intake into `payroll_entry`
- PAYE/NIC evidence status classification
- Payroll review-case generation for partial evidence
- FPS/EPS reminder obligation creation
- Payroll review summary reporting

## CLI
```powershell
python -m uk_accounting payroll-import-csv .\payroll.csv
python -m uk_accounting payroll-reminders --period-key 2026-04
python -m uk_accounting payroll-review-summary
```

## Scope Note
This phase provides local workflow scaffolding and does not submit payroll filings to external services.
