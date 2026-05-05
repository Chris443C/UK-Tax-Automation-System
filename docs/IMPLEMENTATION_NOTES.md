# Implementation Notes

## 2026-05-04 - Backlog Item 01

### Scope
- Unified workspace/database path resolution between CLI and migrations.
- Added configuration regression tests for default and overridden paths.
- Added actionable error handling for unwritable database parent directories.

### Code Changes
- `src/uk_accounting/settings.py`
  - Added shared path resolver helpers.
  - Added `ensure_db_parent` runtime validation with actionable message.
- `src/uk_accounting/storage/sqlite.py`
  - Delegates default path resolution to shared settings helpers.
- `migrations/migrate.py`
  - Refactored into `run_migrations(...)`.
  - Uses shared resolver and supports `--db-path`.
  - Keeps standalone execution by adding `src/` to `sys.path`.
- `tests/test_backlog_item_01_configuration.py`
  - Added six regression tests covering configuration, CLI/migrations consistency, and failure-path handling.
- `pytest.ini`
  - Restricts test discovery to `tests/`.

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_backlog_item_01_configuration.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- `pip_audit` reported known vulnerabilities in environment packages; no automatic upgrades were applied in this item.
- `ruff` is not installed/configured in this environment.

## 2026-05-04 - Backlog Item 02

### Scope
- Consolidated active package tree to `src/uk_accounting`.
- Removed legacy duplicate `src/engine` tree.
- Added regression tests proving canonical imports and CLI health behavior.

### Code Changes
- Removed `src/engine/...` legacy package tree.
- Added `tests/test_backlog_item_02_source_tree.py`:
  - canonical import checks
  - legacy tree absence check
  - test suite import hygiene check
  - CLI health smoke test after consolidation

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_backlog_item_02_source_tree.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- `pip_audit` findings unchanged from item 01 and tracked in review notes.

## 2026-05-04 - Backlog Item 03

### Scope
- Expanded regression coverage for core MVP behaviors and failure paths.
- Added deterministic end-to-end SQLite ingestion test from synthetic CSV.
- Added migration idempotency and workspace bootstrap coverage.

### Code Changes
- Added fixture: `tests/fixtures/sample_transactions.csv`.
- Added helper: `tests/helpers.py` for migration module loading.
- Added tests:
  - `tests/test_workspace_bootstrap.py`
  - `tests/test_migrations.py`
  - `tests/test_csv_import_and_query.py`
  - `tests/test_cli_negative_paths.py`
- Refactored `tests/test_backlog_item_01_configuration.py` to use shared helper.
- Updated CSV importer to use timezone-aware UTC timestamp generation.

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_workspace_bootstrap.py tests/test_migrations.py tests/test_csv_import_and_query.py tests/test_cli_negative_paths.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- Test suite now covers settings, migration, workspace bootstrap, CSV import, transaction queries, end-to-end ingestion, and negative-path CLI behavior.

## 2026-05-04 - Backlog Item 04

### Scope
- Replaced float-based money parsing/processing in active ingestion and query paths with `Decimal`.
- Added minor-unit storage columns and migration backfill.
- Added monetary edge-case regression tests.

### Code Changes
- `src/uk_accounting/engine/ingestion/csv_import.py`
  - `parse_amount` now returns `Decimal`.
  - Added strict `decimal_to_minor_units`.
  - Stored canonical amount strings plus exact minor-unit integers.
  - Updated import fingerprint generation to avoid float formatting.
- `src/uk_accounting/storage/repositories.py`
  - Writes `amount_minor` and `balance_after_minor`.
- `src/uk_accounting/engine/query/transactions.py`
  - Reconstructs exact decimal string outputs from minor units.
- `migrations/sql/004_amount_minor_units.sql`
  - Adds minor-unit columns and backfills existing rows.
- `tests/test_monetary_precision.py`
  - Covers decimal parsing edge cases and exact query/storage behavior.

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_monetary_precision.py tests/test_csv_import_and_query.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- Active money paths no longer rely on Python float arithmetic.

## 2026-05-04 - Backlog Item 05

### Scope
- Hardened CLI validation for list limits and CSV mappings.
- Added fail-fast, actionable CLI error behavior for invalid inputs.

### Code Changes
- `src/uk_accounting/cli/main.py`
  - Added explicit limit validation (`--limit` must be `>= 0`).
  - `0` limit is supported and returns an empty result set.
  - Added strict CSV mapping validation for required/blank/duplicate mappings.
  - Added CSV header validation against mapped columns.
  - Standardized error output with safe non-traceback CLI failures.
- Added `tests/test_cli_validation.py` to cover limit and mapping validation scenarios.

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_cli_validation.py tests/test_cli_negative_paths.py tests/test_csv_import_and_query.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- Invalid limits no longer risk returning unbounded transaction sets.

## 2026-05-04 - Backlog Item 06

### Scope
- Added local document intake foundation with hashing, registration, metadata capture, and extraction hooks.

### Code Changes
- Added document intake module:
  - `src/uk_accounting/engine/documents/intake.py`
  - supported file scanning
  - SHA-256 source hashing
  - duplicate detection by source hash
  - PDF text extraction support (`pdfplumber` when available)
  - OCR hook interface for image-based documents
  - extracted text persistence in workspace normalized docs path
- Added repository helpers:
  - `find_document_by_source_hash`
  - `insert_document`
  - `insert_document_extraction`
- Added CLI command:
  - `intake-documents` with optional `--intake-dir`
- Added tests:
  - `tests/test_document_intake.py`
  - scan/registration/hash/duplicate coverage
  - PDF and OCR hook mocking
  - missing/unsupported file handling
  - no raw extracted text leakage in results
  - CLI command behavior

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_document_intake.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- OCR remains optional and safely mockable for offline default tests.

## 2026-05-04 - Backlog Item 07

### Scope
- Implemented deterministic document-to-transaction matching pipeline with confidence scoring and unresolved handling.

### Code Changes
- Added matching engine:
  - `src/uk_accounting/engine/matching/pipeline.py`
  - deterministic score rules for amount/date/reference/counterparty
  - near-tie duplicate candidate detection
  - low-confidence unresolved handling
  - persisted `match_result` rows with reason codes and provenance
  - unmatched transaction/document query views
- Added CLI commands:
  - `match-documents`
  - `list-unmatched-transactions`
  - `list-unmatched-documents`
- Added tests:
  - `tests/test_matching_pipeline.py`
  - `tests/test_cli_matching_commands.py`
  - scenarios for exact/fuzzy/counterparty/reference/duplicate/low-confidence/unmatched/provenance behaviors

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_matching_pipeline.py tests/test_cli_matching_commands.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- Matching remains deterministic and review-first: unresolved/suggested outputs are preserved for operator review.

## 2026-05-04 - Backlog Item 08

### Scope
- Implemented deterministic transaction categorisation and VAT treatment pipeline with explicit rule precedence.

### Code Changes
- Added categorisation engine:
  - `src/uk_accounting/engine/categorisation/vat.py`
  - counterparty rules
  - keyword rules
  - fallback category and review-required handling
  - VAT component calculations and VAT entry persistence
  - VAT summary output aggregation
- Added CLI commands:
  - `categorise-vat`
  - `vat-summary`
- Added tests:
  - `tests/test_categorisation_vat.py`
  - `tests/test_cli_categorisation_vat.py`
  - rule match, precedence, fallback/review, VAT mapping, summary output coverage

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_categorisation_vat.py tests/test_cli_categorisation_vat.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- Uncertain categorisation paths resolve to review-required fallback (`mixed_review` VAT treatment).

## 2026-05-04 - Backlog Item 09

### Scope
- Implemented accountant-ready export generation from local processed data.

### Code Changes
- Added export engine:
  - `src/uk_accounting/engine/exports/reports.py`
  - transaction CSV export
  - VAT pack JSON
  - accountant pack JSON
  - financial overview JSON
  - unresolved-items JSON
- Added CLI command:
  - `export-pack` with configurable `--output-dir`
- Added tests:
  - `tests/test_exports.py`
  - `tests/test_cli_exports.py`
  - coverage for file creation, exact amount serialization, unresolved report outputs, and output-path behavior

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_exports.py tests/test_cli_exports.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- Export outputs avoid raw document text and focus on structured accountant-facing metadata.

## 2026-05-04 - Backlog Item 10

### Scope
- Implemented review queue case generation, status tracking, and override logging.

### Code Changes
- Added review queue engine:
  - `src/uk_accounting/engine/review_queue/layer.py`
  - generates review cases from unmatched/unresolved/review-required signals
  - supports case listing and status updates
  - supports override logging writes
- Added CLI commands:
  - `refresh-review-queue`
  - `list-review-cases`
  - `update-review-case`
  - `log-override`
- Added tests:
  - `tests/test_review_queue.py`
  - `tests/test_cli_review_queue.py`
  - case generation, classification, status updates, and override logging coverage

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_review_queue.py tests/test_cli_review_queue.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- Review queue now captures operational follow-up actions for unresolved bookkeeping states.

## 2026-05-04 - Backlog Item 11

### Scope
- Added operational dashboards and counterparty rule editing support.

### Code Changes
- Added dashboard engine:
  - `src/uk_accounting/engine/dashboards/operations.py`
  - unresolved workload dashboard
  - filing status/deadline dashboard
  - export-browser listing
- Added counterparty rule editor backend:
  - `src/uk_accounting/engine/categorisation/counterparty_rules.py`
  - list/upsert/delete operations
- Updated categorisation pipeline to include DB-backed counterparty rule overrides.
- Added CLI commands:
  - `dashboard-unresolved`
  - `dashboard-filings`
  - `dashboard-exports`
  - `counterparty-rules-list`
  - `counterparty-rules-upsert`
  - `counterparty-rules-delete`
- Added tests:
  - `tests/test_dashboards.py`
  - `tests/test_counterparty_rule_editor.py`
  - `tests/test_cli_dashboards_rules.py`

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_dashboards.py tests/test_counterparty_rule_editor.py tests/test_cli_dashboards_rules.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- Dashboard data is local and query-based, aligned to offline-safe operations.

## 2026-05-04 - Backlog Item 12

### Scope
- Improved ingestion robustness with adapter presets, delimiter/date flexibility, and deduplication controls.

### Code Changes
- Added adapter presets:
  - `src/uk_accounting/engine/ingestion/adapters.py`
  - supports `lloyds`, `barclays`, and `semicolon_generic`
- Extended CSV mapping/ingestion:
  - `amount` or split `amount_in`/`amount_out` support
  - delimiter-aware parsing
  - multi-format date parsing (`format1|format2|...`)
  - in-file duplicate row filtering by import fingerprint
- Added cross-import dedup logic in repository batch import:
  - skips normalized inserts when fingerprint already exists
- Updated CLI import validation and adapter support:
  - `--adapter`
  - `--amount-in`, `--amount-out`
  - strict mapping validation compatible with adapter mode
- Added ingestion-quality tests:
  - `tests/test_ingestion_quality.py`
  - updated negative-path CLI expectations

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_ingestion_quality.py tests/test_csv_import_and_query.py tests/test_cli_validation.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- Deduplication uses `import_fingerprint` to prevent duplicate normalized rows across repeated imports.

## 2026-05-04 - Backlog Item 13

### Scope
- Expanded document automation with field extraction and confidence scoring.

### Code Changes
- Added extraction automation module:
  - `src/uk_accounting/engine/documents/automation.py`
  - invoice/receipt-focused regex extraction
  - date/amount normalization
  - per-field confidence payload and overall confidence score
- Updated intake pipeline:
  - extraction fields persisted into `document_extraction`
  - document class updates based on extracted signals
- Extended extraction repository writes to include invoice/supplier/amount/currency/confidence fields.
- Added tests:
  - `tests/test_document_automation.py`
  - extraction correctness, receipt parsing, confidence scoring, and intake integration persistence

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_document_automation.py tests/test_document_intake.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- Automation remains deterministic and transparent; confidence metadata supports downstream review prioritization.

## 2026-05-04 - Backlog Item 14

### Scope
- Added offline-safe HMRC VAT integration scaffolding with sync, status, and controlled submission flow.

### Code Changes
- Added HMRC VAT module:
  - `src/uk_accounting/engine/hmrc/vat_integration.py`
  - mock VAT obligations provider
  - obligation sync into `filing_obligation`
  - status view helper
  - controlled submission workflow requiring explicit confirmation
  - submission signal logging for audit trail
- Added CLI commands:
  - `hmrc-vat-sync`
  - `hmrc-vat-status`
  - `hmrc-vat-submit`
- Added tests:
  - `tests/test_hmrc_vat_integration.py`
  - `tests/test_cli_hmrc_vat.py`

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_hmrc_vat_integration.py tests/test_cli_hmrc_vat.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- Integration remains intentionally offline-safe and does not require live HMRC credentials.

## 2026-05-04 - Backlog Item 15

### Scope
- Added year-end accountant pack expansion outputs.

### Code Changes
- Added year-end pack module:
  - `src/uk_accounting/engine/year_end/pack.py`
  - director loan register export
  - dividend register export
  - fixed asset schedule export
  - year-end question pack
  - corporation tax visibility summary
- Added CLI command:
  - `year-end-pack`
- Added tests:
  - `tests/test_year_end_pack.py`
  - `tests/test_cli_year_end_pack.py`

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_year_end_pack.py tests/test_cli_year_end_pack.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- Year-end outputs are file-based and local-first, aligned with existing export workflows.

## 2026-05-04 - Backlog Item 16

### Scope
- Added payroll intake and reminder/review support scaffolding.

### Code Changes
- Added payroll migration:
  - `migrations/sql/005_payroll_support.sql`
- Added payroll engine:
  - `src/uk_accounting/engine/payroll/support.py`
  - CSV payroll intake
  - PAYE/NIC evidence-status classification
  - payroll review-case creation
  - FPS/EPS reminder obligation generation
  - payroll review summary
- Added CLI commands:
  - `payroll-import-csv`
  - `payroll-reminders`
  - `payroll-review-summary`
- Added tests:
  - `tests/test_payroll_support.py`
  - `tests/test_cli_payroll_support.py`

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_payroll_support.py tests/test_cli_payroll_support.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- Payroll support is local/offline and intentionally scoped to foundational evidence/reminder workflows.

## 2026-05-04 - Backlog Item 17

### Scope
- Added sole-trader / MTD IT mode scaffolding and update-preparation workflow.

### Code Changes
- Added sole trader engine:
  - `src/uk_accounting/engine/sole_trader/mtd_it.py`
  - profile switch to sole-trader mode with MTD IT ruleset metadata
  - quarterly and annual MTD IT update preparation outputs
- Added CLI commands:
  - `sole-trader-enable`
  - `mtd-it-prepare`
- Added tests:
  - `tests/test_sole_trader_mtd_it.py`
  - `tests/test_cli_sole_trader_mtd_it.py`

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_sole_trader_mtd_it.py tests/test_cli_sole_trader_mtd_it.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- MTD IT updates are currently local summary artifacts and do not submit to external systems.

## 2026-05-04 - Backlog Item 18

### Scope
- Added advanced automation scaffolding for anomaly detection, reference suggestions, connector readiness, and accountant question-pack generation.

### Code Changes
- Added advanced automation module:
  - `src/uk_accounting/engine/automation/advanced.py`
  - open banking connector status scaffold
  - anomaly scan with signal generation
  - smarter reference suggestion helper
  - accountant question-pack generation from open review cases
- Added CLI commands:
  - `automation-open-banking-status`
  - `automation-anomaly-scan`
  - `automation-reference-suggestions`
  - `automation-question-pack`
- Added tests:
  - `tests/test_advanced_automation.py`
  - `tests/test_cli_advanced_automation.py`

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_advanced_automation.py tests/test_cli_advanced_automation.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src migrations tests`
- Dependency audit: `python -m pip_audit`

### Notes
- Advanced automation remains transparent and local/offline by default.

## 2026-05-05 - Post-Backlog Hardening

### Scope
- Dependency vulnerability remediation and documentation accuracy cleanup after backlog completion.

### Code Changes
- Updated dependency floor in `pyproject.toml`:
  - `python-dotenv>=1.2.2`
- Updated `README.md`:
  - corrected known limitations to reflect implemented document/matching/categorisation/export features
  - clarified remaining limitations (offline integration scaffolds and OCR quality dependency)
  - kept `pip_audit` as a standard validation command

### Validation Evidence
- Full tests: `python -m pytest -q` (pass)
- Compile check: `python -m compileall src migrations tests` (pass)
- Dependency audit: `python -m pip_audit` (pass, no known vulnerabilities)

### Notes
- No JavaScript lockfiles were found in the repository, so CVE Lite checks are not applicable.

## 2026-05-05 - CI Validation Workflow

### Scope
- Add automated validation in GitHub Actions aligned with local test and audit commands.

### Code Changes
- Added `.github/workflows/ci.yml`:
  - Python 3.13 setup
  - editable install of project dependencies
  - `pytest` regression suite
  - compile-time validation
  - dependency vulnerability audit
- Updated `README.md` with CI workflow details.

### Validation Evidence
- Full tests: `python -m pytest -q` (pass)
- Compile check: `python -m compileall src migrations tests` (pass)
- Dependency audit: `python -m pip_audit` (pass)

### Notes
- Workflow remains local-first/offline-safe in application logic and does not require integration credentials.

## 2026-05-05 - Workstream 1 (Next Phase): Clean Repo Hygiene

### Scope
- Resolve untracked hygiene files and make fixture/planning file treatment explicit and intentional.

### Code and Documentation Changes
- Removed duplicate root-level `sample.csv`.
- Kept canonical synthetic fixture `tests/fixtures/sample.csv`.
- Kept historical planning note `docs/review-remediation-plan.md`.
- Added source-of-truth phase plan `docs/next-implementation-phase.md`.
- Updated fixture policy in:
  - `README.md`
  - `docs/testing-strategy.md`
- Added completion and review notes:
  - `docs/workstream-01-repo-hygiene-completion.md`
  - `docs/reviews/workstream-01-repo-hygiene-review-2026-05-05.md`

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_csv_import_and_query.py tests/test_cli_negative_paths.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src`

### Notes
- No sensitive or live financial data was found in the resolved files.

## 2026-05-05 - Workstream 2 (Next Phase): Full End-to-End Operator Smoke Script

### Scope
- Add a reproducible operator smoke path covering the local bookkeeping flow from migration through exports.

### Code and Documentation Changes
- Added operator script:
  - `scripts/operator-smoke.ps1`
- Added synthetic document fixtures:
  - `tests/fixtures/documents/invoice-001.png`
  - `tests/fixtures/documents/receipt-001.png`
- Added smoke wrapper test:
  - `tests/test_operator_smoke_script.py`
- Added smoke documentation:
  - `docs/operator-smoke-test.md`
- Updated:
  - `README.md`
  - `docs/testing-strategy.md`
  - `docs/next-implementation-phase.md`
- Added completion/review notes:
  - `docs/workstream-02-operator-smoke-completion.md`
  - `docs/reviews/workstream-02-operator-smoke-review-2026-05-05.md`

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_operator_smoke_script.py tests/test_csv_import_and_query.py tests/test_document_intake.py tests/test_matching_pipeline.py tests/test_categorisation_vat.py tests/test_exports.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src`
- Dependency audit: `python -m pip_audit`

### Notes
- Smoke flow is offline-safe by default and uses synthetic fixtures only.

## 2026-05-05 - Workstream 3 (Next Phase): Live Integration Readiness (Sandbox + Mock-First)

### Scope
- Add explicit integration-mode gating, credential requirements, dry-run controls, and mock-first coverage for HMRC/Open Banking.

### Code and Documentation Changes
- Added integration readiness helpers:
  - `src/uk_accounting/engine/integrations/readiness.py`
  - `src/uk_accounting/engine/integrations/__init__.py`
- Updated HMRC integration behavior:
  - mode resolution (`mock` default, `sandbox`/`live` opt-in)
  - credential checks for sandbox/live modes
  - dry-run default for sandbox/live submission path
  - live-submission gate requiring `UK_ACCOUNTING_HMRC_ALLOW_LIVE_SUBMISSION=1`
- Updated Open Banking readiness:
  - mode-gated connector status/handshake checks
  - deterministic mock transaction payload support
- Updated CLI:
  - `hmrc-vat-sync --mode`
  - `hmrc-vat-submit --mode --execute-submission`
  - `automation-open-banking-mock-transactions`
- Added/updated tests:
  - `tests/test_hmrc_vat_integration.py`
  - `tests/test_cli_hmrc_vat.py`
  - `tests/test_advanced_automation.py`
  - `tests/test_cli_advanced_automation.py`
  - `tests/test_integration_readiness.py`
  - `pytest.ini` marker for `sandbox_opt_in`
- Added/updated docs:
  - `README.md`
  - `docs/hmrc-vat-integration.md`
  - `docs/advanced-automation.md`
  - `docs/testing-strategy.md`
  - `docs/integration-readiness-runbook.md`
  - `docs/next-implementation-phase.md`
  - completion/review notes for Workstream 3

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_hmrc_vat_integration.py tests/test_cli_hmrc_vat.py tests/test_advanced_automation.py tests/test_cli_advanced_automation.py tests/test_integration_readiness.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src`
- Dependency audit: `python -m pip_audit`

### Notes
- Default test suite remains offline-safe; sandbox success-path tests are opt-in only.

## 2026-05-05 - Post-Phase CI Sandbox Gate

### Scope
- Add continuous CI execution for sandbox opt-in integration tests.

### Code and Documentation Changes
- Updated `.github/workflows/ci.yml` with `sandbox-opt-in` job that runs:
  - `python -m pytest -q -m sandbox_opt_in`
  - synthetic sandbox credentials via environment variables
- Updated:
  - `README.md`
  - `docs/testing-strategy.md`

### Validation Evidence
- `python -m pytest -q -m sandbox_opt_in` (pass)
- `python -m pytest -q` (pass)
- `python -m compileall src` (pass)

### Notes
- Sandbox CI gate stays credential-safe and synthetic-only.

## 2026-05-05 - Phase 2 Workstream 1: HMRC Sandbox Adapter Implementation

### Scope
- Replace HMRC sandbox sync stubs with a structured adapter path while preserving mock defaults and dry-run/live safety gates.

### Code and Documentation Changes
- Added:
  - `src/uk_accounting/engine/hmrc/sandbox_client.py`
    - `HMRCSandboxClient` protocol
    - request/response mapping helpers
    - `StaticHMRCSandboxClient` offline-safe adapter
- Updated:
  - `src/uk_accounting/engine/hmrc/vat_integration.py`
    - sandbox sync routed through adapter layer
    - live sync gated by `UK_ACCOUNTING_HMRC_ALLOW_LIVE_SYNC`
    - mock default behavior retained
    - dry-run submission behavior retained
- Added tests:
  - `tests/test_hmrc_sandbox_adapter.py`
- Updated docs:
  - `README.md`
  - `docs/hmrc-vat-integration.md`
  - `docs/integration-readiness-runbook.md`
  - `docs/next-implementation-phase-2.md`
  - completion/review notes for this workstream

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_hmrc_sandbox_adapter.py tests/test_hmrc_vat_integration.py tests/test_cli_hmrc_vat.py tests/test_integration_readiness.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src`
- Dependency audit: `python -m pip_audit`

### Notes
- No credential values are emitted in HMRC sync/submission payloads.

## 2026-05-05 - Phase 2 Workstream 2: Open Banking Sandbox Adapter Implementation

### Scope
- Replace Open Banking sandbox status stubs with adapter-backed handshake/status and deterministic payload mapping into normalized transaction import flow.

### Code and Documentation Changes
- Added:
  - `src/uk_accounting/engine/open_banking/sandbox_connector.py`
  - `src/uk_accounting/engine/open_banking/__init__.py`
  - `tests/fixtures/open_banking/sandbox_payload.json`
  - `tests/test_open_banking_sandbox_adapter.py`
- Updated:
  - `src/uk_accounting/engine/automation/advanced.py`
    - adapter-backed handshake/status path
    - deterministic import flow via `import_open_banking_transactions`
    - live connect/import gates
  - `src/uk_accounting/cli/main.py`
    - `automation-open-banking-import --mode`
  - related integration and CLI tests
- Updated docs:
  - `README.md`
  - `docs/advanced-automation.md`
  - `docs/integration-readiness-runbook.md`
  - `docs/testing-strategy.md`
  - `docs/next-implementation-phase-2.md`
  - completion/review notes for this workstream

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_open_banking_sandbox_adapter.py tests/test_advanced_automation.py tests/test_cli_advanced_automation.py tests/test_integration_readiness.py tests/test_csv_import_and_query.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src`
- Dependency audit: `python -m pip_audit`

### Notes
- Default tests remain credential-free and offline-safe.

## 2026-05-05 - Phase 2 Workstream 3: Integration Observability and Retry Controls

### Scope
- Add auditable integration run logging, deterministic retry controls, idempotency safeguards, and health summary output.

### Code and Documentation Changes
- Added migration:
  - `migrations/sql/006_integration_observability.sql`
- Added:
  - `src/uk_accounting/engine/integrations/observability.py`
  - integration event logging and health summary helpers
  - deterministic retry executor and failure classification
  - idempotency key/result helpers
- Updated:
  - `src/uk_accounting/engine/hmrc/vat_integration.py`
    - run-event logging and classification
    - sandbox sync retries
    - duplicate submission prevention by idempotency key
  - `src/uk_accounting/engine/automation/advanced.py`
    - Open Banking status/import observability and retries
  - `src/uk_accounting/engine/dashboards/operations.py`
    - integration health dashboard view
  - `src/uk_accounting/cli/main.py`
    - `dashboard-integrations` command
- Added tests:
  - `tests/test_integration_observability.py`
  - updates to dashboard/CLI/integration tests
- Updated docs:
  - `README.md`
  - `docs/integration-readiness-runbook.md`
  - `docs/integration-observability.md`
  - `docs/testing-strategy.md`
  - `docs/next-implementation-phase-2.md`
  - completion/review notes for this workstream

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_integration_observability.py tests/test_hmrc_vat_integration.py tests/test_open_banking_sandbox_adapter.py tests/test_integration_readiness.py tests/test_dashboards.py tests/test_cli_dashboards_rules.py tests/test_cli_hmrc_vat.py tests/test_cli_advanced_automation.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src`
- Dependency audit: `python -m pip_audit`

### Notes
- Integration events intentionally store redacted operational metadata only.

## 2026-05-05 - Phase 2 Workstream 4: Sandbox-Only Opt-In E2E Integration Smoke

### Scope
- Add explicit opt-in sandbox integration smoke coverage for HMRC and Open Banking adapter flows.

### Code and Documentation Changes
- Added:
  - `scripts/integration-sandbox-smoke.ps1`
  - `tests/test_integration_sandbox_smoke.py`
  - `docs/integration-sandbox-smoke.md`
- Updated:
  - `pytest.ini` marker registration for `integration_sandbox_smoke`
  - `README.md`
  - `docs/testing-strategy.md`
  - `docs/next-implementation-phase-2.md`
  - completion/review notes for this workstream

### Validation Evidence
- Focused tests: `python -m pytest -q tests/test_integration_sandbox_smoke.py tests/test_hmrc_vat_integration.py tests/test_open_banking_sandbox_adapter.py`
- Opt-in marker test: `UK_ACCOUNTING_ENABLE_SANDBOX_SMOKE=1 python -m pytest -q -m integration_sandbox_smoke tests/test_integration_sandbox_smoke.py`
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src`
- Dependency audit: `python -m pip_audit`

### Notes
- Sandbox smoke runner is explicitly disabled unless opt-in enablement is provided.

## 2026-05-05 - Phase 2 Workstream 5: Release Hardening for Sandbox Beta

### Scope
- Finalize operator-actionable release hardening docs for sandbox beta operation, rollback, and guardrails.

### Code and Documentation Changes
- Updated:
  - `docs/integration-readiness-runbook.md` (failure/recovery playbooks)
  - `README.md` (known limitations, guardrails, documentation links)
  - `docs/next-implementation-phase-2.md` (phase completion status)
- Added:
  - `docs/sandbox-beta-release-checklist.md`
  - `docs/sandbox-beta-rollback-drill.md`
  - `docs/sandbox-beta-release-notes-template.md`
  - completion/review notes for this workstream

### Validation Evidence
- Full tests: `python -m pytest -q`
- Compile check: `python -m compileall src`
- Dependency audit: `python -m pip_audit`

### Notes
- Release hardening content preserves explicit opt-in and mock-default safety posture.
