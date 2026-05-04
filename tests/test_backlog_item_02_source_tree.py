from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

from uk_accounting.cli.main import main as cli_main

ROOT = Path(__file__).resolve().parents[1]


def test_canonical_package_tree_imports() -> None:
    assert importlib.import_module("uk_accounting.engine.ingestion.csv_import") is not None
    assert importlib.import_module("uk_accounting.engine.query.transactions") is not None


def test_legacy_engine_tree_removed() -> None:
    assert not (ROOT / "src" / "engine").exists()


def test_tests_do_not_reference_legacy_engine_tree() -> None:
    for path in (ROOT / "tests").rglob("*.py"):
        if path.name == "test_backlog_item_02_source_tree.py":
            continue
        text = path.read_text(encoding="utf-8")
        assert "src.engine" not in text
        assert "from engine import" not in text
        assert "import engine" not in text


def test_cli_health_still_works_after_import_cleanup(
    monkeypatch,
    tmp_path: Path,
    capsys,
) -> None:
    workspace = (tmp_path / "workspace").resolve()
    db_path = (workspace / "data" / "app.db").resolve()

    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))
    monkeypatch.setattr(sys, "argv", ["uk_accounting", "health"])

    assert cli_main() == 0
    payload = json.loads(capsys.readouterr().out)

    assert payload["db_path"] == str(db_path)
    assert payload["workspace"] == str(workspace)
