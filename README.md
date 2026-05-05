# UK Tax Automation System

## Project Overview
Local-first UK bookkeeping and tax-prep engine for small businesses.  
Current focus is the MVP core: deterministic CSV ingestion, shared configuration, SQLite-backed processing, and accountant-ready controls.

## Implementation Status (Prioritized Backlog)
- `01` Configuration and migrations consistency: `Completed` (May 4, 2026)
- `02` Source tree consolidation: `Completed` (May 4, 2026)
- `03` Real test coverage: `Completed` (May 4, 2026)
- `04` Monetary precision hardening: `Completed` (May 4, 2026)
- `05` CLI validation hardening: `Completed` (May 4, 2026)
- `06` Document intake: `Completed` (May 4, 2026)
- `07` Matching pipeline: `Completed` (May 4, 2026)
- `08` Categorisation and VAT treatment: `Completed` (May 4, 2026)
- `09` Exports: `Completed` (May 4, 2026)
- `10` Review queue layer: `Completed` (May 4, 2026)
- `11` Operational dashboards: `Completed` (May 4, 2026)
- `12` Ingestion quality improvements: `Completed` (May 4, 2026)
- `13` Document automation expansion: `Completed` (May 4, 2026)
- `14` HMRC VAT integration: `Completed` (May 4, 2026, offline scaffolding)
- `15` Year-end pack expansion: `Completed` (May 4, 2026)
- `16` Payroll support: `Completed` (May 4, 2026)
- `17` Sole trader / MTD IT mode: `Completed` (May 4, 2026)
- `18` Advanced automation: `Completed` (May 4, 2026)

## Setup
1. Create and activate a Python 3.13+ virtual environment.
2. Install dependencies:
```powershell
python -m pip install -e .
```
3. Run tests:
```powershell
python -m pytest -q
```

## Workspace and Database Configuration
Configuration is resolved from shared settings used by both CLI and migrations.

- `UK_ACCOUNTING_WORKSPACE` (optional): workspace root
- `UK_ACCOUNTING_DB_PATH` (optional): SQLite file path override
- `UK_ACCOUNTING_ENV` (optional): environment label (default `development`)

Resolution order:
1. `UK_ACCOUNTING_DB_PATH` when set
2. `<resolved workspace>/data/app.db`

Example:
```powershell
$env:UK_ACCOUNTING_WORKSPACE = ".\workspace_alt"
$env:UK_ACCOUNTING_DB_PATH = ".\workspace_alt\data\custom.db"
python .\migrations\migrate.py
python -m uk_accounting health
```

## Migrations
Run all SQL migrations into the configured database:
```powershell
python .\migrations\migrate.py
```

Optional direct DB override:
```powershell
python .\migrations\migrate.py --db-path .\workspace\data\app.db
```

## CLI Usage
Health check:
```powershell
python -m uk_accounting health
```

Import CSV:
```powershell
python -m uk_accounting import-csv .\tests\fixtures\sample.csv --booking-date booking_date --amount amount --currency currency --description description --reference reference
```

Ingest documents:
```powershell
python -m uk_accounting intake-documents
```

Run matching:
```powershell
python -m uk_accounting match-documents
python -m uk_accounting list-unmatched-transactions
python -m uk_accounting list-unmatched-documents
```

Run categorisation and VAT:
```powershell
python -m uk_accounting categorise-vat
python -m uk_accounting vat-summary
```

Review queue operations:
```powershell
python -m uk_accounting refresh-review-queue
python -m uk_accounting list-review-cases
```

Operational dashboards:
```powershell
python -m uk_accounting dashboard-unresolved
python -m uk_accounting dashboard-filings
python -m uk_accounting dashboard-exports
python -m uk_accounting dashboard-integrations
```

HMRC VAT (offline-safe scaffold):
```powershell
python -m uk_accounting hmrc-vat-sync
python -m uk_accounting hmrc-vat-status
python -m uk_accounting hmrc-vat-submit --obligation-id hmrc-q1-2026 --submitted-by operator --confirm
```

HMRC VAT sandbox mode (explicit opt-in + dry-run default):
```powershell
$env:UK_ACCOUNTING_HMRC_MODE = "sandbox"
$env:UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_ID = "sandbox-client-id"
$env:UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_SECRET = "sandbox-client-secret"
python -m uk_accounting hmrc-vat-sync --mode sandbox
python -m uk_accounting hmrc-vat-submit --obligation-id hmrc-q1-2026 --submitted-by operator --confirm --mode sandbox
```

HMRC live sync/submit remain gated by default:
```powershell
$env:UK_ACCOUNTING_HMRC_MODE = "live"
$env:UK_ACCOUNTING_HMRC_LIVE_CLIENT_ID = "live-client-id"
$env:UK_ACCOUNTING_HMRC_LIVE_CLIENT_SECRET = "live-client-secret"
python -m uk_accounting hmrc-vat-sync --mode live
python -m uk_accounting hmrc-vat-submit --obligation-id hmrc-q1-2026 --submitted-by operator --confirm --mode live --execute-submission
```

Year-end pack:
```powershell
python -m uk_accounting year-end-pack
```

Payroll support:
```powershell
python -m uk_accounting payroll-import-csv .\payroll.csv
python -m uk_accounting payroll-reminders --period-key 2026-04
python -m uk_accounting payroll-review-summary
```

Sole trader / MTD IT:
```powershell
python -m uk_accounting sole-trader-enable --legal-name "Jane Example"
python -m uk_accounting mtd-it-prepare --tax-year-start 2026
```

Open Banking readiness:
```powershell
python -m uk_accounting automation-open-banking-status
python -m uk_accounting automation-open-banking-mock-transactions
python -m uk_accounting automation-open-banking-import --mode mock
```

Open Banking sandbox mode (adapter-backed handshake/status + import path):
```powershell
$env:UK_ACCOUNTING_OPEN_BANKING_MODE = "sandbox"
$env:UK_ACCOUNTING_OPEN_BANKING_SANDBOX_CLIENT_ID = "sandbox-client-id"
$env:UK_ACCOUNTING_OPEN_BANKING_SANDBOX_CLIENT_SECRET = "sandbox-client-secret"
python -m uk_accounting automation-open-banking-status
python -m uk_accounting automation-open-banking-import --mode sandbox
```

List transactions:
```powershell
python -m uk_accounting list-transactions --limit 50
```

## Operator Smoke Script
Run the full local operator flow in an isolated workspace:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\operator-smoke.ps1
```

Optional workspace override:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\operator-smoke.ps1 -WorkspacePath .\workspace\smoke-run
```

The script executes:
- bootstrap via workspace/env setup
- migrations
- synthetic CSV import
- synthetic document intake
- matching
- categorisation and VAT summary
- export pack generation

Expected deterministic signals:
- imported transactions: `2`
- registered documents: `2`
- matched count: `0`
- unmatched transactions: `2`
- unmatched documents: `2`

Expected generated files are written to the isolated workspace, including:
- `05-deliverables/exports/transactions_export.csv`
- `05-deliverables/exports/vat_pack.json`
- `05-deliverables/exports/accountant_pack.json`
- `05-deliverables/exports/financial_overview.json`
- `05-deliverables/exports/unresolved_items.json`
- `05-deliverables/smoke_summary.json`

## Sandbox Integration Smoke
Opt-in integration smoke runner (disabled by default):
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\integration-sandbox-smoke.ps1 -EnableSandboxSmoke
```

Opt-in marker tests:
```powershell
$env:UK_ACCOUNTING_ENABLE_SANDBOX_SMOKE = "1"
python -m pytest -q -m integration_sandbox_smoke
```

## Supported Import Formats
- CSV transaction imports via explicit column mapping (`import-csv`)
- Adapter-based imports (`--adapter lloyds|barclays|semicolon_generic`)
- Local document intake for PDF/image files (`intake-documents`)

## Current Feature Status
- Document intake: local intake foundation implemented (scan/hash/register/PDF+OCR hooks)
- Document automation: invoice/receipt field extraction with confidence scoring implemented
- Matching: deterministic matching pipeline with confidence and unresolved handling implemented
- Categorisation and VAT: deterministic counterparty/keyword/fallback rules with VAT summary implemented
- Exports: accountant-ready pack generation implemented (VAT pack, accountant pack, CSV, overview, unresolved report)

## MVP Core Status
- MVP-critical items `01` through `09` are implemented and test-covered.

## Security and Privacy Notes
- Local-first default processing
- No live HMRC/Open Banking credentials required for default tests
- Do not commit live financial documents, credentials, DB files, or generated exports
- Use synthetic fixtures for tests
- Integration modes default to `mock`; `sandbox`/`live` modes are explicit opt-in via environment variables
- Sandbox/live credential values are never emitted in payloads; only credential presence status is exposed

## Fixture Policy
- Canonical synthetic transaction fixture: `tests/fixtures/sample.csv`
- Do not use or commit duplicate root-level sample fixtures.
- Keep all automated test fixtures under `tests/fixtures/` only.

## Testing and Validation Commands
- `python -m pytest -q`
- `python -m compileall src migrations tests`
- `python -m pip_audit`

## CI Validation
- GitHub Actions workflow `.github/workflows/ci.yml` runs:
  - `python -m pytest -q`
  - `python -m compileall src migrations tests`
  - `python -m pip_audit`
- Separate CI job `sandbox-opt-in` runs `python -m pytest -q -m sandbox_opt_in` with synthetic sandbox credentials.
- Integration sandbox tests are opt-in via `UK_ACCOUNTING_ENABLE_SANDBOX_TESTS=1` (`@pytest.mark.sandbox_opt_in`).

## Integration Runbook
- See `docs/integration-readiness-runbook.md` for sandbox/live opt-in setup, credential environment variables, dry-run behavior, and rollback steps.
- See `docs/integration-observability.md` for integration run events, retry policy, idempotency safeguards, and health summary usage.
- See `docs/integration-sandbox-smoke.md` for opt-in integration smoke workflow.
- See `docs/sandbox-beta-release-checklist.md` for release readiness validation.
- See `docs/sandbox-beta-rollback-drill.md` for rollback and recovery drill steps.
- See `docs/sandbox-beta-release-notes-template.md` for release-note preparation.

## Known Limitations
- HMRC/Open Banking remain mock-first; sandbox adapters are controlled and live operations stay explicitly gated
- OCR quality depends on optional local OCR tooling and image quality
- `ruff` is not configured/installed in this environment

## Operational Guardrails
- Keep `mock` mode as default for all integrations.
- Enable `sandbox` or `live` only with explicit operator intent and credential setup.
- Keep live gates disabled by default unless release sign-off is complete.
- Never store or print credential values in logs, payloads, or artifacts.

## Next Backlog Item
- MVP and prioritized backlog items `01` through `18` are complete.
- Next implementation phase 2 complete: Workstream 1 through Workstream 5.
