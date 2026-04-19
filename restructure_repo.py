#!/usr/bin/env python3
"""
Restructure the repository into the recommended uk-accounting-tool layout.

What this script does:
- Creates the target directory structure if it does not exist
- Moves common existing folders into the new structure where safe
- Creates placeholder files if they do not already exist
- Never overwrites existing files
- Prints a summary of what it changed

Run from the repository root, e.g.:
    python restructure_repo.py
"""

from __future__ import annotations

from pathlib import Path
import shutil

ROOT = Path.cwd()

CREATED_DIRS = []
CREATED_FILES = []
MOVED_PATHS = []
SKIPPED = []
WARNINGS = []


def log(msg: str) -> None:
    print(msg)


def text_block(s: str) -> str:
    return "\n".join(line.rstrip() for line in s.strip("\n").splitlines()) + "\n"


def ensure_dir(path: Path) -> None:
    if not path.exists():
        path.mkdir(parents=True, exist_ok=True)
        CREATED_DIRS.append(str(path.relative_to(ROOT)))


def write_placeholder(path: Path, content: str) -> None:
    if path.exists():
        SKIPPED.append(f"file exists: {path.relative_to(ROOT)}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")
    CREATED_FILES.append(str(path.relative_to(ROOT)))


def move_path(src: Path, dst: Path) -> None:
    if not src.exists():
        SKIPPED.append(f"missing source: {src.relative_to(ROOT)}")
        return
    if dst.exists():
        WARNINGS.append(
            f"destination already exists, not moved: {src.relative_to(ROOT)} -> {dst.relative_to(ROOT)}"
        )
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(dst))
    MOVED_PATHS.append(f"{src.relative_to(ROOT)} -> {dst.relative_to(ROOT)}")


def ensure_init(pkg_dir: Path) -> None:
    write_placeholder(pkg_dir / "__init__.py", '"""Package marker."""')


def main() -> int:
    required_dirs = [
        ROOT / "docs",
        ROOT / "migrations",
        ROOT / "migrations" / "sql",
        ROOT / "tests",
        ROOT / "tests" / "unit",
        ROOT / "tests" / "integration",
        ROOT / "tests" / "fixtures",
        ROOT / "ui",
        ROOT / "ui" / "Pages",
        ROOT / "workspace",
        ROOT / "workspace" / "00-entity",
        ROOT / "workspace" / "01-intake",
        ROOT / "workspace" / "02-normalized",
        ROOT / "workspace" / "03-ledger",
        ROOT / "workspace" / "04-status",
        ROOT / "workspace" / "05-deliverables",
        ROOT / "workspace" / "06-knowledge-base",
        ROOT / "workspace" / ".planning",
        ROOT / "workspace" / "data",
        ROOT / "workspace" / "logs",
        ROOT / "workspace" / "temp",
        ROOT / "src",
        ROOT / "src" / "uk_accounting",
        ROOT / "src" / "uk_accounting" / "cli",
        ROOT / "src" / "uk_accounting" / "engine",
        ROOT / "src" / "uk_accounting" / "engine" / "ingestion",
        ROOT / "src" / "uk_accounting" / "engine" / "extraction",
        ROOT / "src" / "uk_accounting" / "engine" / "matching",
        ROOT / "src" / "uk_accounting" / "engine" / "tax_logic",
        ROOT / "src" / "uk_accounting" / "engine" / "reconciliation",
        ROOT / "src" / "uk_accounting" / "integrations",
        ROOT / "src" / "uk_accounting" / "models",
        ROOT / "src" / "uk_accounting" / "storage",
        ROOT / "src" / "uk_accounting" / "utils",
    ]
    for d in required_dirs:
        ensure_dir(d)

    move_map = [
        (ROOT / "cli", ROOT / "src" / "uk_accounting" / "cli"),
        (ROOT / "src" / "engine", ROOT / "src" / "uk_accounting" / "engine"),
        (ROOT / "src" / "integrations", ROOT / "src" / "uk_accounting" / "integrations"),
        (ROOT / "src" / "models", ROOT / "src" / "uk_accounting" / "models"),
        (ROOT / "src" / "utils", ROOT / "src" / "uk_accounting" / "utils"),
    ]
    for src, dst in move_map:
        move_path(src, dst)

    package_dirs = [
        ROOT / "src" / "uk_accounting",
        ROOT / "src" / "uk_accounting" / "cli",
        ROOT / "src" / "uk_accounting" / "engine",
        ROOT / "src" / "uk_accounting" / "engine" / "ingestion",
        ROOT / "src" / "uk_accounting" / "engine" / "extraction",
        ROOT / "src" / "uk_accounting" / "engine" / "matching",
        ROOT / "src" / "uk_accounting" / "engine" / "tax_logic",
        ROOT / "src" / "uk_accounting" / "engine" / "reconciliation",
        ROOT / "src" / "uk_accounting" / "integrations",
        ROOT / "src" / "uk_accounting" / "models",
        ROOT / "src" / "uk_accounting" / "storage",
        ROOT / "src" / "uk_accounting" / "utils",
        ROOT / "tests",
    ]
    for pkg in package_dirs:
        ensure_init(pkg)

    write_placeholder(
        ROOT / ".gitignore",
        text_block("""
        __pycache__/
        *.pyc
        .pytest_cache/
        .venv/
        .env
        workspace/data/
        workspace/logs/
        workspace/temp/
        """)
    )

    write_placeholder(
        ROOT / ".env.example",
        text_block("""
        HMRC_CLIENT_ID=
        HMRC_CLIENT_SECRET=
        HMRC_REDIRECT_URI=
        EMAIL_PROVIDER=
        EMAIL_USERNAME=
        EMAIL_PASSWORD=
        """)
    )

    write_placeholder(
        ROOT / "README.md",
        text_block("""
        # uk-accounting-tool

        Local-first UK accounting and tax automation system.

        ## Run
        ```bash
        python -m uk_accounting
        ```
        """)
    )

    write_placeholder(
        ROOT / "pyproject.toml",
        text_block("""
        [build-system]
        requires = ["setuptools>=68", "wheel"]
        build-backend = "setuptools.build_meta"

        [project]
        name = "uk-accounting"
        version = "0.1.0"
        description = "Local-first UK accounting and tax automation tool"
        requires-python = ">=3.11"

        [tool.setuptools]
        package-dir = {"" = "src"}

        [tool.setuptools.packages.find]
        where = ["src"]
        """)
    )

    write_placeholder(
        ROOT / "src" / "uk_accounting" / "__main__.py",
        text_block("""
        from uk_accounting.cli.main import main

        if __name__ == "__main__":
            raise SystemExit(main())
        """)
    )

    write_placeholder(
        ROOT / "src" / "uk_accounting" / "settings.py",
        text_block("""
        """Application settings and environment loading."""
        """)
    )

    write_placeholder(
        ROOT / "src" / "uk_accounting" / "bootstrap.py",
        text_block("""
        """Workspace bootstrap helpers."""
        """)
    )

    write_placeholder(
        ROOT / "src" / "uk_accounting" / "cli" / "main.py",
        text_block("""
        def main() -> int:
            print("uk_accounting CLI placeholder")
            return 0
        """)
    )

    write_placeholder(
        ROOT / "src" / "uk_accounting" / "integrations" / "hmrc_api.py",
        text_block("""
        """HMRC API adapter layer.

        Transport and authentication only.
        Do not place VAT business rules here.
        """
        """)
    )

    write_placeholder(
        ROOT / "src" / "uk_accounting" / "integrations" / "email_fetcher.py",
        text_block("""
        """Email ingestion adapter layer."""
        """)
    )

    placeholder_files = [
        (ROOT / "src" / "uk_accounting" / "storage" / "sqlite.py", '"""SQLite access layer."""'),
        (ROOT / "src" / "uk_accounting" / "storage" / "files.py", '"""Filesystem access helpers."""'),
        (ROOT / "src" / "uk_accounting" / "models" / "base.py", '"""Base models and shared schema types."""'),
        (ROOT / "src" / "uk_accounting" / "engine" / "matching" / "service.py", '"""Transaction-to-document matching service."""'),
        (ROOT / "src" / "uk_accounting" / "engine" / "reconciliation" / "service.py", '"""Ledger and completeness reconciliation service."""'),
        (ROOT / "src" / "uk_accounting" / "engine" / "tax_logic" / "vat.py", '"""UK VAT logic module."""'),
    ]
    for path, content in placeholder_files:
        write_placeholder(path, content)

    write_placeholder(
        ROOT / "migrations" / "README.md",
        text_block("""
        # Migrations

        Place ordered SQL migrations in `migrations/sql/`.

        Run them with:
        ```bash
        python migrations/migrate.py
        ```
        """)
    )

    write_placeholder(
        ROOT / "migrations" / "migrate.py",
        text_block("""
        import sqlite3
        from pathlib import Path

        ROOT = Path(__file__).resolve().parent.parent
        DB_PATH = ROOT / "workspace" / "data" / "app.db"
        SQL_DIR = ROOT / "migrations" / "sql"

        def main() -> int:
            DB_PATH.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(DB_PATH)
            try:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS schema_migrations (filename TEXT PRIMARY KEY, applied_at TEXT DEFAULT CURRENT_TIMESTAMP)"
                )
                applied = {row[0] for row in conn.execute("SELECT filename FROM schema_migrations")}
                for sql_file in sorted(SQL_DIR.glob("*.sql")):
                    if sql_file.name in applied:
                        continue
                    sql = sql_file.read_text(encoding="utf-8")
                    with conn:
                        conn.executescript(sql)
                        conn.execute(
                            "INSERT INTO schema_migrations(filename) VALUES (?)",
                            (sql_file.name,),
                        )
                    print(f"Applied {sql_file.name}")
                return 0
            finally:
                conn.close()

        if __name__ == "__main__":
            raise SystemExit(main())
        """)
    )

    write_placeholder(
        ROOT / "migrations" / "sql" / "001_initial_schema.sql",
        text_block("""
        CREATE TABLE IF NOT EXISTS entity_profile (
            id INTEGER PRIMARY KEY,
            legal_name TEXT,
            company_number TEXT,
            utr TEXT,
            vat_number TEXT,
            base_currency TEXT
        );

        CREATE TABLE IF NOT EXISTS counterparty (
            counterparty_id TEXT PRIMARY KEY,
            display_name TEXT NOT NULL,
            type TEXT NOT NULL
        );
        """)
    )

    write_placeholder(
        ROOT / "ui" / "Program.cs",
        text_block("""
        // Placeholder .NET entrypoint
        """)
    )

    print("")
    print("Restructure complete.")
    print("")

    if MOVED_PATHS:
        print("Moved paths:")
        for item in MOVED_PATHS:
            print(f"  - {item}")
        print("")

    if CREATED_DIRS:
        print("Created directories:")
        for item in CREATED_DIRS:
            print(f"  - {item}")
        print("")

    if CREATED_FILES:
        print("Created files:")
        for item in CREATED_FILES:
            print(f"  - {item}")
        print("")

    if WARNINGS:
        print("Warnings:")
        for item in WARNINGS:
            print(f"  - {item}")
        print("")

    if SKIPPED:
        print("Skipped:")
        for item in SKIPPED:
            print(f"  - {item}")
        print("")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
