from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from uk_accounting.settings import ensure_db_parent, resolve_db_path

SQL_DIR = ROOT / "migrations" / "sql"


def run_migrations(db_path: str | Path | None = None) -> int:
    resolved_db_path = ensure_db_parent(resolve_db_path(db_path=db_path))

    conn = sqlite3.connect(resolved_db_path)
    conn.execute("PRAGMA foreign_keys = ON;")

    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                filename TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        applied = {
            row[0]
            for row in conn.execute("SELECT filename FROM schema_migrations ORDER BY filename")
        }

        sql_files = sorted(SQL_DIR.glob("*.sql"))
        if not sql_files:
            print("No migration files found.")
            return 0

        for sql_file in sql_files:
            if sql_file.name in applied:
                print(f"Skipping {sql_file.name} (already applied)")
                continue

            sql = sql_file.read_text(encoding="utf-8")
            with conn:
                conn.executescript(sql)
                conn.execute(
                    "INSERT INTO schema_migrations (filename) VALUES (?)",
                    (sql_file.name,),
                )
            print(f"Applied {sql_file.name}")

        print(f"Done. Database path: {resolved_db_path}")
        return 0
    finally:
        conn.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run SQLite migrations for UK Accounting.")
    parser.add_argument(
        "--db-path",
        help="Optional override for SQLite database path. Falls back to UK_ACCOUNTING_DB_PATH, then workspace/data/app.db.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    return run_migrations(db_path=args.db_path)


if __name__ == "__main__":
    raise SystemExit(main())
