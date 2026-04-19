# SQLite Schema + Migrations Pack

This pack gives you a runnable SQLite schema and migration flow for the UK Tax Automation System.

## Files

- `migrate.py` — applies migrations in order
- `sql/001_initial_schema.sql` — core tables
- `sql/002_indexes.sql` — indexes for common query paths
- `sql/003_views.sql` — useful reporting/query views

## Run

From your repo root, place these files under:

```text
migrations/
├── migrate.py
└── sql/
    ├── 001_initial_schema.sql
    ├── 002_indexes.sql
    └── 003_views.sql
```

Then run:

```bash
python migrations/migrate.py
```

This creates the SQLite DB at:

```text
workspace/data/app.db
```

## Notes

- Migrations are tracked in `schema_migrations`
- Each SQL file is only applied once
- Views can be recreated safely with `DROP VIEW IF EXISTS`
- Foreign keys are enabled during migration execution
