# Operational Dashboards

## Dashboard Views
- `dashboard-unresolved`: unresolved workload summary
  - open/in-progress review cases
  - unmatched transactions/documents
  - unresolved match count
- `dashboard-filings`: filing obligation status and due-obligation listing
- `dashboard-exports`: generated export-file browser with size/timestamp metadata

## Counterparty Rule Editor
Rule editor commands:
- `counterparty-rules-list`
- `counterparty-rules-upsert`
- `counterparty-rules-delete`

These rules are persisted in `counterparty` and used by categorisation precedence.

## CLI Examples
```powershell
python -m uk_accounting dashboard-unresolved
python -m uk_accounting dashboard-filings
python -m uk_accounting dashboard-exports
python -m uk_accounting counterparty-rules-upsert --name "Example Vendor" --category software --vat-treatment standard_input
```
