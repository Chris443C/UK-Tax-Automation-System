# Exports

## Generated Deliverables
- `transactions_export.csv`
- `vat_pack.json`
- `accountant_pack.json`
- `financial_overview.json`
- `unresolved_items.json`

## CLI
```powershell
python -m uk_accounting export-pack
python -m uk_accounting export-pack --output-dir .\workspace\05-deliverables\exports
```

## Output Scope
- Uses local processed data only.
- Includes provenance-oriented IDs where relevant.
- Excludes raw document text and sensitive credential material.

## Data Integrity
- Transaction export uses exact amount strings reconstructed from minor units.
- VAT pack includes summary and detailed entries.
- Unresolved report includes unmatched transactions/documents and review-required items.

## Test Coverage
- VAT pack generation
- Accountant pack generation
- CSV transaction export
- Financial overview output
- Unresolved report output
- Exact-value export assertions
- Configurable output-path assertions
- `.gitignore` export-path protection check
