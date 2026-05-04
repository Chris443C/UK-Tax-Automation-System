"""SQLite access layer for the UK Tax Automation System.

Recommended save path in your repo:
    src/uk_accounting/storage/sqlite.py
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Sequence

from uk_accounting.settings import ensure_db_parent as ensure_configured_db_parent
from uk_accounting.settings import resolve_db_path as resolve_db_path_from_settings

DEFAULT_DB_PATH = Path("workspace/data/app.db")


def resolve_db_path(db_path: str | Path | None = None) -> Path:
    """Resolve the SQLite database path."""
    if db_path is None:
        return resolve_db_path_from_settings()
    return Path(db_path).expanduser().resolve()


def ensure_db_parent(db_path: str | Path | None = None) -> Path:
    """Ensure the parent directory for the DB exists and return the resolved DB path."""
    resolved = resolve_db_path(db_path)
    return ensure_configured_db_parent(resolved)


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Create a SQLite connection with sensible defaults."""
    resolved = ensure_db_parent(db_path)
    conn = sqlite3.connect(resolved)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def connection(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager for SQLite connections."""
    conn = get_connection(db_path)
    try:
        yield conn
    finally:
        conn.close()


def fetch_all(
    query: str,
    params: Sequence[Any] | None = None,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Execute a query and return all rows as dictionaries."""
    with connection(db_path) as conn:
        cursor = conn.execute(query, params or [])
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def fetch_one(
    query: str,
    params: Sequence[Any] | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any] | None:
    """Execute a query and return a single row as a dictionary, if found."""
    with connection(db_path) as conn:
        cursor = conn.execute(query, params or [])
        row = cursor.fetchone()
        return dict(row) if row else None


def execute(
    query: str,
    params: Sequence[Any] | None = None,
    db_path: str | Path | None = None,
) -> None:
    """Execute a write statement and commit."""
    with connection(db_path) as conn:
        with conn:
            conn.execute(query, params or [])


def execute_script(
    script: str,
    db_path: str | Path | None = None,
) -> None:
    """Execute a SQL script and commit."""
    with connection(db_path) as conn:
        with conn:
            conn.executescript(script)


def table_exists(table_name: str, db_path: str | Path | None = None) -> bool:
    """Check whether a table exists in the SQLite DB."""
    row = fetch_one(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table' AND name = ?
        """,
        [table_name],
        db_path=db_path,
    )
    return row is not None


def list_tables(db_path: str | Path | None = None) -> list[str]:
    """List all tables in the SQLite DB."""
    rows = fetch_all(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        ORDER BY name
        """,
        db_path=db_path,
    )
    return [row["name"] for row in rows]


def healthcheck(db_path: str | Path | None = None) -> dict[str, Any]:
    """Return basic DB health information."""
    resolved = resolve_db_path(db_path)
    exists = resolved.exists()

    result: dict[str, Any] = {
        "db_path": str(resolved),
        "exists": exists,
        "tables": [],
    }

    if exists:
        result["tables"] = list_tables(resolved)

    return result
