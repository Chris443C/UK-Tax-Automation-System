# UK Tax Automation System — Repo Structure v2

## 1. Recommended Repository Layout

```text
uk-accounting-tool/
├── README.md
├── pyproject.toml
├── .env.example
├── .gitignore
├── docs/
│   ├── prd.md
│   ├── architecture.md
│   ├── roadmap.md
│   ├── schemas.md
│   ├── project-structure.md
│   ├── repo-structure-v2.md
│   ├── mvp.md
│   └── tasks.md
├── migrations/
│   ├── README.md
│   ├── migrate.py
│   └── sql/
│       └── 001_initial_schema.sql
├── tests/
│   ├── __init__.py
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── ui/
│   ├── Pages/
│   └── Program.cs
├── workspace/
│   ├── 00-entity/
│   ├── 01-intake/
│   ├── 02-normalized/
│   ├── 03-ledger/
│   ├── 04-status/
│   ├── 05-deliverables/
│   ├── 06-knowledge-base/
│   ├── .planning/
│   ├── data/
│   ├── logs/
│   └── temp/
└── src/
    └── uk_accounting/
        ├── __init__.py
        ├── __main__.py
        ├── settings.py
        ├── bootstrap.py
        ├── cli/
        │   ├── __init__.py
        │   └── main.py
        ├── engine/
        │   ├── __init__.py
        │   ├── ingestion/
        │   │   └── __init__.py
        │   ├── extraction/
        │   │   └── __init__.py
        │   ├── matching/
        │   │   └── __init__.py
        │   ├── tax_logic/
        │   │   └── __init__.py
        │   └── reconciliation/
        │       └── __init__.py
        ├── integrations/
        │   ├── __init__.py
        │   ├── hmrc_api.py
        │   └── email_fetcher.py
        ├── models/
        │   └── __init__.py
        ├── storage/
        │   └── __init__.py
        └── utils/
            └── __init__.py
```

## 2. Why this structure is better

### Clear package boundary
The Python application lives under `src/uk_accounting/`.

That gives you:
- clean imports
- clean packaging
- reliable `python -m uk_accounting`
- easier test discovery
- less confusion between repo structure and runtime structure

### Better separation of concerns
- `cli/` handles commands
- `engine/` holds finance logic
- `integrations/` handles external systems only
- `storage/` handles SQLite/filesystem access
- `models/` holds Pydantic/domain models
- `workspace/` holds runtime data, not source code

### Safer long-term growth
This avoids a common failure mode where:
- tax logic gets mixed into API wrappers
- CLI code gets mixed into domain logic
- source code and runtime artefacts get tangled

## 3. Key design rules

1. `integrations/hmrc_api.py` must never own VAT logic.
2. `ui/` must never become the source of business rules.
3. `workspace/` should normally be gitignored.
4. `migrations/` should contain SQL and migration runners only.
5. `engine/reconciliation/` should stay separate from `engine/matching/`.
6. `storage/` should be introduced early, even before all storage code exists.

## 4. Minimal starter file expectations

### `src/uk_accounting/__main__.py`
Used for:

```bash
python -m uk_accounting
```

### `src/uk_accounting/cli/main.py`
Owns CLI entrypoint wiring.

### `src/uk_accounting/bootstrap.py`
Good place for workspace bootstrap helpers.

### `src/uk_accounting/settings.py`
Good place for environment/config loading.

### `migrations/migrate.py`
Runs `.sql` files in order.

## 5. Placeholder file policy

Placeholder files are acceptable for:
- package markers
- future module boundaries
- initial scaffolding

Each placeholder should:
- be small
- say what the file is for
- avoid pretending real logic exists

## 6. Migration notes from your current layout

If your current structure is:

```text
uk-accounting-tool/
├── cli/
├── src/
│   ├── engine/
│   ├── integrations/
│   ├── models/
│   └── utils/
├── ui/
├── tests/
├── .env.example
├── pyproject.toml
└── README.md
```

Then the main changes are:

- move `cli/` under `src/uk_accounting/cli/`
- nest all Python source under `src/uk_accounting/`
- split `src/engine/` into `src/uk_accounting/engine/`
- create `storage/`
- create `workspace/`
- add `__main__.py`, `settings.py`, and `bootstrap.py`

## 7. Recommended next build order after restructuring

1. `settings.py`
2. `bootstrap.py`
3. `storage/`
4. `models/`
5. CSV ingestion
6. document ingestion
7. matching
8. categorisation
9. VAT logic
10. exports
11. migrations
12. UI

## 8. Summary

This is the best version of the repo shape for your intended stack because it keeps:
- Python as the finance engine
- .NET as optional UI only
- migrations separate
- runtime data separate
- imports clean
- future growth controlled
