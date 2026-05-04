# Configuration and Migrations

## Objective
Keep CLI commands and migration runner aligned on the same workspace and database path resolution.

## Environment Variables
- `UK_ACCOUNTING_WORKSPACE`: optional workspace root path
- `UK_ACCOUNTING_DB_PATH`: optional explicit SQLite DB path
- `UK_ACCOUNTING_ENV`: optional runtime environment label

## Resolution Rules
1. Resolve workspace from `UK_ACCOUNTING_WORKSPACE`, else `workspace`.
2. Resolve database path from `UK_ACCOUNTING_DB_PATH` when set.
3. Otherwise use `<workspace>/data/app.db`.
4. Create DB parent directory if needed; fail with actionable error if directory creation is not permitted.

## CLI and Migration Consistency
- CLI loads settings through `uk_accounting.settings.load_settings()`.
- Migrations resolve DB path through the same `uk_accounting.settings.resolve_db_path(...)` helper.
- Both paths are now deterministic and test-covered.

## Commands
```powershell
python .\migrations\migrate.py
python .\migrations\migrate.py --db-path .\workspace\data\app.db
python -m uk_accounting health
```

## Regression Tests
- Default workspace/DB resolution
- `UK_ACCOUNTING_WORKSPACE` override
- `UK_ACCOUNTING_DB_PATH` override
- CLI and migrations path consistency
- Alternate workspace/DB operation in temporary paths
- Unwritable DB parent error path
