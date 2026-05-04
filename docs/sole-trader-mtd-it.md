# Sole Trader / MTD IT Mode

## Implemented
- Entity profile switch to `sole_trader`
- MTD IT mode marker and ruleset metadata
- Quarterly summary update preparation
- Annual summary update preparation

## CLI
```powershell
python -m uk_accounting sole-trader-enable --legal-name "Jane Example"
python -m uk_accounting mtd-it-prepare --tax-year-start 2026
```

## Output
- Quarterly MTD IT summary JSON
- Annual MTD IT summary JSON

## Scope Note
This stage prepares local update artifacts only; no live MTD IT submission API integration is performed.
