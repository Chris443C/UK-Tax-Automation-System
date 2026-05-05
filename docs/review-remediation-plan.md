# Review Remediation Plan

This document turns the repository review into an execution plan. It focuses on the concrete defects found in the current codebase, in the order they should be fixed.

## 1. Unify configuration and migration behavior

Problem:
- `migrations/migrate.py` is hard-coded to `workspace/data/app.db`.
- The CLI uses `UK_ACCOUNTING_WORKSPACE` and `UK_ACCOUNTING_DB_PATH` from `src/uk_accounting/settings.py`.
- Result: non-default environments break, because migrations and runtime commands do not target the same database.

Work:
1. Replace the hard-coded migration paths with settings-driven resolution.
2. Make `migrations/migrate.py` reuse the same workspace/db-path logic as the application package.
3. Ensure `health`, `import-csv`, `list-transactions`, and `migrate.py` all point at the same DB when env vars are set.
4. Add a regression test that sets `UK_ACCOUNTING_WORKSPACE` and `UK_ACCOUNTING_DB_PATH` and verifies the CLI can migrate, import, and query the alternate database.

Exit criteria:
- Migration and runtime commands use the same resolved database path.
- A non-default workspace/database works end to end.

## 2. Remove the duplicate source tree

Problem:
- There are two engine trees:
  - `src/engine/...`
  - `src/uk_accounting/engine/...`
- The old tree includes a malformed package file `src/engine/query/___init__.py`.
- This creates drift risk and makes it easy to patch one code path but not the other.

Work:
1. Make `src/uk_accounting/engine/...` the sole source of truth.
2. Delete or quarantine the legacy `src/engine/...` tree once no imports depend on it.
3. Verify `src/engine/query/___init__.py` is not being used as a real package init anywhere.
4. Update any documentation that still describes the old layout.

Exit criteria:
- Only one engine implementation remains in the active import path.
- There is no duplicate CSV importer or transaction query module.

## 3. Fix monetary precision handling

Problem:
- CSV parsing uses `float` for amounts and balance fields in `src/uk_accounting/engine/ingestion/csv_import.py`.
- Accounting data should not rely on binary floating-point for persisted monetary values.

Work:
1. Replace float parsing with `Decimal` for amount and balance fields.
2. Preserve exact string-to-number conversion semantics for CSV import.
3. Store amounts in a format that stays exact through ingest, query, and export.
4. Review the SQLite schema and model types to make sure they reflect the chosen numeric representation consistently.
5. Add tests covering:
   - simple positive and negative amounts
   - values with commas and parentheses
   - values that would expose float rounding issues

Exit criteria:
- Monetary values are parsed and persisted without float drift.
- Tests prove the importer preserves exact values.

## 4. Validate query limits and user input

Problem:
- `list-transactions` accepts any integer limit.
- SQLite treats `LIMIT -1` as unbounded, which makes it possible to accidentally fetch the full table.

Work:
1. Reject negative limits in the CLI argument layer.
2. Clamp or validate the query helper so it cannot return an unbounded result set through a negative limit.
3. Decide whether `0` is valid and test that behavior explicitly.
4. Add tests for valid, zero, and negative limits.

Exit criteria:
- Negative `--limit` values fail fast.
- The query layer cannot be used to silently remove the row cap.

## 5. Add coverage around the current integration path

Problem:
- The repository currently has little visible regression coverage around the new ingest/query flow.

Work:
1. Add tests for:
   - workspace bootstrap
   - SQLite migration
   - CSV import
   - transaction listing
   - path resolution through environment variables
2. Make one integration test exercise the full happy path from CSV file to imported records to query output.
3. Make one negative-path test exercise the alternate workspace bug fixed in item 1.

Exit criteria:
- The main import/query flow is covered by automated tests.
- The configuration regression is locked down.

## 6. Clean up packaging and project layout

Problem:
- The repository still has a scaffold-like layout and a minimal `pyproject.toml`.
- Some docs still reflect the pre-restructure source tree.

Work:
1. Confirm the package layout that should be installed and executed.
2. Update `pyproject.toml` to match the actual runtime package if the project is intended to be installed as a package.
3. Align README and docs with the final source layout.
4. Remove stale references to the old tree once the cleanup in item 2 is complete.

Exit criteria:
- The documented layout matches the code that actually runs.
- Packaging metadata matches the intended import path.

## Suggested order of execution

1. Fix configuration and migration path resolution.
2. Remove the duplicate source tree.
3. Switch monetary parsing away from float.
4. Harden query limit validation.
5. Add regression tests.
6. Clean up packaging and docs.

## Definition of done

The repository is in a stable state when:
- migrations and runtime commands target the same workspace/database
- there is one active engine package
- monetary values are exact
- query limits are bounded
- regression tests cover the import/query path
- docs match the codebase
