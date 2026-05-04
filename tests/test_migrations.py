from __future__ import annotations

import sqlite3
from pathlib import Path

from tests.helpers import load_migrate_module


def test_migrations_create_expected_tables_and_are_idempotent(tmp_path: Path) -> None:
    db_path = tmp_path / "workspace" / "data" / "app.db"
    module = load_migrate_module()

    assert module.run_migrations(db_path=str(db_path)) == 0
    assert db_path.exists()

    with sqlite3.connect(db_path) as conn:
        first_count = conn.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0]
        assert first_count >= 3
        table_names = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
        assert "raw_transaction" in table_names
        assert "normalized_transaction" in table_names

    assert module.run_migrations(db_path=str(db_path)) == 0

    with sqlite3.connect(db_path) as conn:
        second_count = conn.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0]
        assert second_count == first_count
