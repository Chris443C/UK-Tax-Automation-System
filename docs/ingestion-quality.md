# Ingestion Quality

## Enhancements
- Adapter presets for common bank/export formats:
  - `lloyds`
  - `barclays`
  - `semicolon_generic`
- Split debit/credit mapping support via `amount_in` and `amount_out`.
- Delimiter-aware parsing (`comma`, `semicolon`, `tab`, `pipe` via sniffing or explicit adapter delimiter).
- Multi-format date parsing with fallback format chains (`fmt1|fmt2|fmt3`).
- Duplicate protection:
  - in-file duplicate row skip by fingerprint
  - cross-import normalized dedup by `import_fingerprint`

## CLI Import
```powershell
python -m uk_accounting import-csv bank.csv --adapter lloyds --source-account-id lloyds_main
python -m uk_accounting import-csv generic.csv --booking-date Date --amount-in Credit --amount-out Debit --currency Currency
```

## Validation Behavior
- Requires either:
  - `--amount`, or
  - both `--amount-in` and `--amount-out`
- Adapter mode can supply defaults for mapping fields.
- Mapping/header mismatches fail with actionable error output.
