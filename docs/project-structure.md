# UK Tax Automation System — Project Structure

## 1. Purpose

This document defines the recommended repository and code structure for the UK Tax Automation System.

The design goals are:
- fast local development
- deterministic processing
- clear separation of concerns
- easy onboarding
- straightforward testing
- support for both CLI-first and UI-assisted workflows

This structure assumes:
- Python is the system-of-record for financial logic
- .NET Razor Pages is optional for the review UI
- files remain visible and inspectable in the repo
- SQLite is used for indexed operational state

---

## 2. Top-Level Repository Layout

```text
uk-tax-automation/
├─ README.md
├─ pyproject.toml
├─ requirements.txt
├─ .gitignore
├─ .env.example
├─ docs/
│  ├─ prd.md
│  ├─ architecture.md
│  ├─ roadmap.md
│  ├─ schemas.md
│  └─ project-structure.md
├─ uk_accounting/
├─ tests/
├─ scripts/
├─ examples/
├─ infra/
├─ ui/
└─ workspace/
```

### Top-level purpose
- `docs/` — product and technical documentation
- `uk_accounting/` — Python application code
- `tests/` — test suite
- `scripts/` — helper scripts and maintenance tasks
- `examples/` — sample config and sample input data
- `infra/` — Docker, packaging, environment setup
- `ui/` — optional Razor Pages app
- `workspace/` — local runtime folder for data and outputs, typically gitignored

---

## 3. Recommended Runtime Workspace Layout

This is the operational filesystem used by the engine.

```text
workspace/
├─ 00-entity/
├─ 01-intake/
├─ 02-normalized/
├─ 03-ledger/
├─ 04-status/
├─ 05-deliverables/
├─ 06-knowledge-base/
├─ .planning/
├─ data/
│  ├─ app.db
│  └─ cache/
├─ logs/
└─ temp/
```

### Notes
- `workspace/` should be externalised from core source code where practical
- for local development it may live inside repo and be gitignored
- in production-like local usage it may live in a dedicated user directory

---

## 4. Python Application Layout

```text
uk_accounting/
├─ __init__.py
├─ __main__.py
├─ version.py
├─ settings.py
├─ bootstrap.py
│
├─ cli/
├─ core/
├─ ingestion/
├─ extraction/
├─ matching/
├─ categorization/
├─ tax/
├─ reconciliation/
├─ exports/
├─ storage/
├─ services/
├─ integrations/
├─ knowledge/
└─ utils/
```

This package layout keeps business domains separated while allowing clean service orchestration.

---

## 5. Package Breakdown

## 5.1 `cli/`

Purpose:
Implements command-line entrypoints and subcommands.

Suggested files:

```text
cli/
├─ app.py
├─ commands_sync.py
├─ commands_query.py
├─ commands_export.py
├─ commands_hygiene.py
├─ commands_review.py
└─ formatting.py
```

Responsibilities:
- parse CLI arguments
- call services
- render human-readable output
- return meaningful exit codes

Should not contain:
- tax calculation logic
- persistence logic
- extraction logic

---

## 5.2 `core/`

Purpose:
Shared foundational models, schemas, enums, constants, and validation.

Suggested files:

```text
core/
├─ models.py
├─ enums.py
├─ schemas.py
├─ validation.py
├─ exceptions.py
├─ constants.py
└─ types.py
```

Responsibilities:
- canonical types
- validation helpers
- shared enums
- domain exceptions
- reusable schema definitions

---

## 5.3 `ingestion/`

Purpose:
Handles input discovery and initial import of transactions and documents.

Suggested files:

```text
ingestion/
├─ csv_import.py
├─ email_import.py
├─ file_scan.py
├─ statement_import.py
├─ dedupe.py
└─ source_registry.py
```

Responsibilities:
- scan intake folders
- read CSVs
- fingerprint files
- import email attachments
- preserve source metadata
- create raw records

---

## 5.4 `extraction/`

Purpose:
Extracts structured fields from documents.

Suggested files:

```text
extraction/
├─ pdf_extract.py
├─ receipt_ocr.py
├─ invoice_fields.py
├─ bank_statement_fields.py
├─ text_cleanup.py
└─ confidence.py
```

Responsibilities:
- PDF text extraction
- OCR
- invoice field parsing
- extraction confidence scoring
- document text storage

---

## 5.5 `matching/`

Purpose:
Links normalized documents to normalized transactions.

Suggested files:

```text
matching/
├─ rules.py
├─ scorer.py
├─ linker.py
├─ vendor_alias.py
└─ review_flags.py
```

Responsibilities:
- rule-driven matching
- score calculation
- reason code generation
- unresolved-case detection

---

## 5.6 `categorization/`

Purpose:
Assigns bookkeeping categories and related review flags.

Suggested files:

```text
categorization/
├─ vendor_rules.py
├─ keyword_rules.py
├─ heuristics.py
├─ classifier.py
└─ overrides.py
```

Responsibilities:
- counterparty-driven categorisation
- keyword and reference matching
- category fallback logic
- category override handling

Important:
This module suggests or assigns category state, but the real tax consequences remain explicit in `tax/`.

---

## 5.7 `tax/`

Purpose:
Owns tax interpretation logic.

Suggested files:

```text
tax/
├─ vat.py
├─ vat_codes.py
├─ corporation_tax_flags.py
├─ payroll_flags.py
├─ director_loan.py
├─ dividends.py
└─ deadlines.py
```

Responsibilities:
- VAT logic
- period calculations
- director loan analysis
- dividend workflow rules
- compliance deadline calculations
- year-end flags

This is one of the most critical packages and should remain deterministic.

---

## 5.8 `reconciliation/`

Purpose:
Validates consistency and completeness of imported and derived data.

Suggested files:

```text
reconciliation/
├─ balances.py
├─ completeness.py
├─ anomalies.py
├─ duplicates.py
└─ period_checks.py
```

Responsibilities:
- balance checks
- duplicate detection
- missing month detection
- unmatched transaction checks
- evidence completeness analysis

---

## 5.9 `exports/`

Purpose:
Builds user-facing and accountant-facing output files.

Suggested files:

```text
exports/
├─ vat_pack.py
├─ accountant_pack.py
├─ overview.py
├─ csv_export.py
├─ markdown_writer.py
└─ templates/
```

Responsibilities:
- produce Markdown reports
- produce CSV exports
- structure deliverables by period
- centralize output formatting rules

---

## 5.10 `storage/`

Purpose:
Abstracts filesystem and SQLite access.

Suggested files:

```text
storage/
├─ sqlite.py
├─ files.py
├─ yaml_store.py
├─ json_store.py
├─ jsonl_store.py
└─ transactions_repo.py
```

Responsibilities:
- SQLite connection and migration handling
- YAML/JSON read/write
- file path utilities
- repository access patterns

---

## 5.11 `services/`

Purpose:
Application orchestration layer.

Suggested files:

```text
services/
├─ sync_service.py
├─ query_service.py
├─ export_service.py
├─ review_service.py
├─ deadline_service.py
└─ hygiene_service.py
```

Responsibilities:
- coordinate multiple lower-level modules
- manage workflow sequencing
- provide stable API for CLI and UI
- concentrate orchestration rather than domain logic

---

## 5.12 `integrations/`

Purpose:
External system connectors.

Suggested files:

```text
integrations/
├─ hmrc/
│  ├─ vat_api.py
│  ├─ auth.py
│  └─ obligations.py
├─ email/
│  ├─ gmail_client.py
│  └─ graph_client.py
├─ banking/
│  ├─ open_banking_client.py
│  └─ import_adapters.py
└─ companies_house/
   └─ deadlines.py
```

Responsibilities:
- HMRC integration
- email retrieval
- Open Banking later
- Companies House helper integrations

Important:
External integrations must remain adapters, not owners of business rules.

---

## 5.13 `knowledge/`

Purpose:
Retrieval and rule support for internal knowledge base content.

Suggested files:

```text
knowledge/
├─ kb_loader.py
├─ atoms.py
├─ wiki.py
└─ retrieval.py
```

Responsibilities:
- index internal guidance
- retrieve counterparty and tax notes
- support explanation surfaces
- expose versioned internal rule packs

---

## 5.14 `utils/`

Purpose:
Low-level shared utilities.

Suggested files:

```text
utils/
├─ dates.py
├─ hashing.py
├─ money.py
├─ text.py
├─ ids.py
└─ logging.py
```

Responsibilities:
- money math helpers
- hashing
- ID generation
- date normalization
- logging setup

---

## 6. Tests Layout

```text
tests/
├─ unit/
│  ├─ test_vat.py
│  ├─ test_matching.py
│  ├─ test_categorization.py
│  ├─ test_extraction.py
│  └─ test_validation.py
├─ integration/
│  ├─ test_sync_transactions.py
│  ├─ test_export_vat_pack.py
│  ├─ test_review_queue.py
│  └─ test_accountant_pack.py
├─ fixtures/
│  ├─ csv/
│  ├─ invoices/
│  ├─ receipts/
│  ├─ entity/
│  └─ expected_outputs/
└─ conftest.py
```

### Testing principles
- unit tests for deterministic business logic
- integration tests for workflow paths
- fixture-based regression tests for exports
- golden-file testing for report outputs where useful

---

## 7. Scripts Layout

```text
scripts/
├─ bootstrap_workspace.py
├─ import_sample_data.py
├─ migrate_db.py
├─ backfill_period.py
├─ run_hygiene.py
└─ rebuild_exports.py
```

Purpose:
- development setup
- migrations
- backfills
- maintenance utilities
- local operational shortcuts

---

## 8. Examples Layout

```text
examples/
├─ entity/
│  ├─ entity.yaml
│  ├─ tax-profile.yaml
│  └─ counterparties.yaml
├─ csv/
├─ invoices/
├─ receipts/
└─ sample_workspace/
```

Purpose:
- sample configs
- sample bank import files
- sample documents
- onboarding demonstrations
- dev/test reproducibility

---

## 9. Infrastructure Layout

```text
infra/
├─ docker/
│  ├─ Dockerfile
│  └─ docker-compose.yml
├─ packaging/
│  └─ windows-build.ps1
└─ ci/
   └─ pipeline-notes.md
```

Purpose:
- container support later
- packaging
- environment notes
- CI/CD references

---

## 10. UI Layout

If the optional review UI is included, recommend:

```text
ui/
├─ UkAccounting.Ui.sln
├─ src/
│  └─ UkAccounting.Web/
│     ├─ Pages/
│     ├─ wwwroot/
│     ├─ Services/
│     ├─ Models/
│     ├─ ViewModels/
│     └─ Program.cs
└─ tests/
```

### UI design rules
- UI is a review surface
- Python engine remains the owner of business logic
- UI should call services or consume structured export/query outputs
- avoid duplicating VAT or categorisation rules in C#

---

## 11. Configuration Files

Recommended root config files:

```text
.env.example
pyproject.toml
requirements.txt
```

Suggested runtime config files:

```text
workspace/00-entity/entity.yaml
workspace/00-entity/tax-profile.yaml
workspace/00-entity/counterparties.yaml
workspace/.planning/open-questions.md
```

Potential future config:
- `app-config.yaml`
- `email-config.yaml`
- `hmrc-config.yaml`
- `logging-config.yaml`

---

## 12. Build and Entry Points

## 12.1 Python CLI
Primary command:

```bash
python -m uk_accounting
```

Potential packaged command later:

```bash
uk-accounting
```

## 12.2 UI startup
Optional local UI:

```bash
dotnet run --project ui/src/UkAccounting.Web
```

---

## 13. Recommended Development Order

1. repo scaffold
2. core schemas and enums
3. storage layer
4. CSV ingestion
5. normalized transactions
6. document ingestion and extraction
7. matching engine
8. categorisation engine
9. VAT engine
10. reconciliation
11. exports
12. review UI
13. integrations

This order gets real value working before adding non-essential complexity.

---

## 14. Recommended Naming Conventions

### Files
- lowercase with hyphens for docs and workspace artifacts
- snake_case for Python modules
- PascalCase for .NET projects/classes

### IDs
Use prefix-based IDs:
- `txn_`
- `doc_`
- `ext_`
- `match_`
- `led_`
- `vat_`
- `rev_`
- `ovr_`
- `exp_`

### Period keys
Use stable keys:
- quarter: `2026-Q2`
- month: `2026-04`
- year: `2025-2026`

---

## 15. Git Strategy

### Commit style
Prefer small commits by workstream:
- `feat: add normalized transaction schema`
- `feat: implement VAT summary export`
- `fix: correct reverse charge box mapping`
- `docs: add workspace structure and schema notes`

### Ignore rules
Likely gitignore items:
- local DB
- temp files
- logs
- secrets
- runtime outputs unless intentionally versioned

---

## 16. Suggested README Outline

Recommended `README.md` sections:
1. project summary
2. goals and constraints
3. architecture summary
4. quick start
5. workspace structure
6. CLI commands
7. example workflow
8. test strategy
9. roadmap
10. safety and accountant review model

---

## 17. Summary

This project structure is designed to stop the codebase drifting into a muddled hybrid of scripts, ad hoc files, and UI-led business logic.

The key rules are:
- Python owns the financial engine
- files remain inspectable
- SQLite supports speed and queries
- services orchestrate workflows
- UI is optional and thin
- documentation lives alongside the product from day one
