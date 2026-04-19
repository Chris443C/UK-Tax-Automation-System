import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "workspace" / "data" / "app.db"
SQL_DIR = ROOT / "migrations" / "sql"


def main() -> int:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")

    try:
        conn.execute(
            '''
            CREATE TABLE IF NOT EXISTS schema_migrations (
                filename TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            '''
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

        print(f"Done. Database path: {DB_PATH}")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
