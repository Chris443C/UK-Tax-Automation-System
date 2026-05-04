# Prioritized Build Backlog

This backlog orders the remaining work by dependency and MVP value. The aim is to get to a usable local bookkeeping and tax-prep core first, then layer on workflow and integrations.

## Implementation Status

- `01` Make configuration and migrations consistent: `Completed` (May 4, 2026)
- `02` Remove source tree duplication: `Completed` (May 4, 2026)
- `03` Add real test coverage: `Completed` (May 4, 2026)
- `04` Fix monetary precision: `Completed` (May 4, 2026)
- `05` Harden CLI validation: `Completed` (May 4, 2026)
- `06` Build document intake: `Completed` (May 4, 2026)
- `07` Build matching pipeline: `Completed` (May 4, 2026)
- `08` Build categorisation and VAT treatment: `Completed` (May 4, 2026)
- `09` Build exports: `Completed` (May 4, 2026)
- `10` Build review queue layer: `Completed` (May 4, 2026)
- `11` Add operational dashboards: `Completed` (May 4, 2026)
- `12` Improve ingestion quality: `Completed` (May 4, 2026)
- `13` Expand document automation: `Completed` (May 4, 2026)
- `14` HMRC VAT integration: `Completed` (May 4, 2026, offline scaffolding)
- `15` Year-end pack expansion: `Completed` (May 4, 2026)
- `16` Payroll support: `Completed` (May 4, 2026)
- `17` Sole trader / MTD IT mode: `Completed` (May 4, 2026)
- `18` Advanced automation: `Completed` (May 4, 2026)

## MVP Critical

These items block a trustworthy Phase 1 system.

### 1. Make configuration and migrations consistent
- Use the same workspace and DB path resolution in CLI commands and `migrations/migrate.py`.
- Support `UK_ACCOUNTING_WORKSPACE` and `UK_ACCOUNTING_DB_PATH` end to end.
- Add regression coverage for alternate workspace/database paths.

Why this comes first:
- Without this, the project cannot reliably run outside the default `workspace/data/app.db`.

### 2. Remove source tree duplication
- Keep `src/uk_accounting/` as the single active package tree.
- Remove or quarantine the legacy `src/engine/` copy.
- Update imports and docs to match the final layout.

Why this comes next:
- Duplicate modules create drift and make future fixes unreliable.

### 3. Add real test coverage
- Add tests for settings, migration, workspace bootstrap, CSV import, and transaction query output.
- Add at least one end-to-end integration test for ingesting sample CSV data into SQLite.
- Add negative-path tests for missing files and invalid CLI inputs.

Why this is MVP critical:
- The current code has visible behavior, but very little regression protection.

### 4. Fix monetary precision
- Replace float-based amount handling with exact decimal handling.
- Keep imported values exact through query, export, and storage paths.
- Cover currency parsing edge cases in tests.

Why this is MVP critical:
- Accounting data should not depend on binary floating-point.

### 5. Harden CLI validation
- Reject negative `--limit` values.
- Decide whether `0` is allowed and test that behavior.
- Validate CSV mapping inputs more strictly.

Why this is MVP critical:
- The CLI should fail fast on invalid usage instead of silently returning unbounded results.

### 6. Build document intake
- Scan intake folders.
- Register documents and source hashes.
- Support PDF text extraction.
- Add a basic OCR hook for scanned receipts/invoices.

Why this is MVP critical:
- Bank CSVs alone are not enough for the accountant-ready workflow described in the roadmap.

### 7. Build the matching pipeline
- Match documents to transactions using deterministic rules.
- Track confidence and unresolved cases.
- Generate match results and unmatched-item views.

Why this is MVP critical:
- The core product promise is reconciliation, not just storage.

### 8. Build categorisation and VAT treatment
- Add counterparty rules.
- Add keyword rules.
- Add fallback category logic.
- Map categories to VAT treatments and summary outputs.

Why this is MVP critical:
- The system needs deterministic bookkeeping and VAT prep, not just raw ingestion.

### 9. Build exports
- Generate VAT pack output.
- Generate accountant pack output.
- Generate CSV transaction export.
- Emit a concise financial overview and unresolved-items report.

Why this is MVP critical:
- The project is only useful if it can produce deliverables an accountant can use.

## High Priority

These items are next once the MVP core is stable.

### 10. Build the review queue layer
- Create review case generation.
- Add issue classification and status tracking.
- Support override logging.

### 11. Add operational dashboards
- Add a dashboard for unresolved work.
- Add deadline and filing status views.
- Add a counterparty rule editor and export browser.

### 12. Improve ingestion quality
- Add bank-format-specific CSV adapters.
- Add deduplication logic.
- Add better parsing for edge-case CSV layouts.

### 13. Expand document automation
- Add invoice field extraction.
- Add receipt-specific parsing.
- Add confidence scoring for extracted fields.

## Later Phases

These are important, but they should wait until the local core is stable.

### 14. HMRC VAT integration
- Read VAT obligations.
- Sync filing status.
- Add controlled submission workflow.
- Log submission actions.

### 15. Year-end pack expansion
- Director loan register.
- Dividend register.
- Fixed asset schedule.
- Year-end accountant questions pack.
- Corporation Tax prep visibility.

### 16. Payroll support
- Payroll intake.
- PAYE/NIC evidence tracking.
- FPS/EPS reminder logic.
- Payroll review cases.

### 17. Sole trader / MTD IT mode
- Alternate entity profile.
- Separate ruleset for income tax mode.
- Quarterly and annual update preparation.

### 18. Advanced automation
- Open Banking connectors.
- Anomaly detection.
- Smarter reference matching.
- Accountant question-pack generation.

## Recommended Build Order

1. Configuration and migrations
2. Remove duplicate source tree
3. Add regression tests
4. Fix monetary precision
5. Harden CLI validation
6. Document intake
7. Matching pipeline
8. Categorisation and VAT treatment
9. Exports
10. Review queue
11. UI/dashboard
12. HMRC integration
13. Year-end, payroll, sole trader, advanced automation

## Definition of MVP Done

The MVP is done when:
- a user can bootstrap the workspace
- migrations and CLI commands use the same database path
- CSVs can be imported deterministically
- documents can be ingested and matched to transactions
- categorisation and VAT summaries are generated
- unresolved items are visible
- accountant-ready exports can be produced
- the flow is covered by automated tests
