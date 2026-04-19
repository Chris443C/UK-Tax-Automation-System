# UK Tax Automation System

A local-first accounting and tax automation system for UK small limited companies.

The project is designed to ingest financial data, normalize and reconcile it deterministically, apply configurable UK tax treatment, and generate accountant-ready outputs with a full audit trail.

## Status

Early scaffold / foundation stage.

The current repo includes:
- Python package structure under `src/uk_accounting`
- SQLite migration runner and initial schema
- workspace bootstrap script
- Pydantic models for core entities
- storage helpers for filesystem and SQLite
- initial technical and product documentation

## Goals

- Ingest bank transactions, invoices, receipts, and correspondence
- Match documents to transactions
- Apply deterministic bookkeeping and VAT logic
- Surface uncertainty through a review queue
- Generate VAT packs and accountant-ready exports
- Keep calculations reproducible and explainable
- Remain local-first and auditable

## Principles

- Deterministic first
- Evidence before judgement
- Config over prompts
- Human review for ambiguity
- Local-first privacy model
- Accountant-in-the-loop

## Current Structure

```text
UK-Tax-Automation-System/
├── docs/
├── migrations/
│   ├── migrate.py
│   └── sql/
├── src/
│   └── uk_accounting/
│       ├── __main__.py
│       ├── settings.py
│       ├── bootstrap_workspace.py
│       ├── cli/
│       ├── models/
│       └── storage/
├── workspace/
├── pyproject.toml
└── .env.example
```

## Getting Started

### 1. Set Python path
From the repo root in PowerShell:

```powershell
$env:PYTHONPATH = ".\src"
```

### 2. Bootstrap the workspace

```powershell
python .\src\uk_accounting\bootstrap_workspace.py --workspace .\workspace
```

This creates the expected runtime folder structure and placeholder files.

### 3. Run the SQLite migrations

```powershell
python .\migrations\migrate.py
```

This creates the SQLite database at:

```text
workspace\data\app.db
```

### 4. Run the package health check

```powershell
python -m uk_accounting
```

Expected output is JSON showing:
- environment
- workspace path
- db path
- whether the DB exists
- discovered tables

## Environment Variables

Optional environment variables:

- `UK_ACCOUNTING_WORKSPACE`
- `UK_ACCOUNTING_DB_PATH`
- `UK_ACCOUNTING_ENV`

Example:

```powershell
$env:UK_ACCOUNTING_WORKSPACE = ".\workspace"
$env:UK_ACCOUNTING_ENV = "development"
$env:PYTHONPATH = ".\src"
python -m uk_accounting
```

## Database

The project currently uses SQLite for local indexed state.

Migration files live in:

```text
migrations/sql/
```

Current migration set:
- `001_initial_schema.sql`
- `002_indexes.sql`
- `003_views.sql`

The migration runner tracks applied files in:

- `schema_migrations`

## Core Components

### `bootstrap_workspace.py`
Creates the standard runtime workspace structure and seed files.

### `models/models.py`
Pydantic models for the core entities used by the system.

### `storage/files.py`
Workspace and filesystem path helpers.

### `storage/sqlite.py`
SQLite connection and helper functions.

### `cli/main.py`
Minimal CLI entrypoint for scaffold verification.

## Documentation

Project docs currently include:
- PRD
- architecture
- roadmap
- schemas
- project structure
- repo structure
- MVP
- task breakdown

These live under:

```text
docs/
```

## Development Notes

At this stage, the intended source of truth is:

- code under `src/uk_accounting`
- migrations under `migrations`
- documentation under `docs`

The following should generally **not** be committed as active runtime artefacts:
- `workspace/`
- `__pycache__/`
- local DB files
- logs
- temp files

## Recommended .gitignore

```gitignore
__pycache__/
*.pyc
.pytest_cache/
.venv/
.env
workspace/
```

## Next Steps

Recommended next implementation slice:

1. CSV bank transaction importer
2. repository/storage write helpers
3. CLI command for importing CSV
4. first bank format support
5. normalization into `raw_transaction` and `normalized_transaction`

After that:
- document ingestion
- matching engine
- categorisation
- VAT logic
- exports

## Project Intent

This is not intended to become a vague AI finance assistant or a black-box tax calculator.

The target is a deterministic accounting operations platform that:
- ingests cleanly
- reconciles reproducibly
- classifies transparently
- generates useful outputs
- leaves edge-case judgement visible and reviewable

## License

Add the license you want to use here.
