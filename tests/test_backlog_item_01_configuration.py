from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from uk_accounting.cli.main import command_health
from uk_accounting.settings import ensure_db_parent, load_settings

ROOT = Path(__file__).resolve().parents[1]
MIGRATE_PATH = ROOT / "migrations" / "migrate.py"


def load_migrate_module():
    spec = importlib.util.spec_from_file_location("uk_accounting_migrate", MIGRATE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load migration module from {MIGRATE_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def clear_path_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("UK_ACCOUNTING_WORKSPACE", raising=False)
    monkeypatch.delenv("UK_ACCOUNTING_DB_PATH", raising=False)


def test_settings_default_workspace_and_database_path(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    clear_path_env(monkeypatch)

    settings = load_settings()

    assert settings.workspace == (tmp_path / "workspace").resolve()
    assert settings.db_path == (tmp_path / "workspace" / "data" / "app.db").resolve()


def test_settings_respects_workspace_environment_variable(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    clear_path_env(monkeypatch)
    custom_workspace = (tmp_path / "custom-workspace").resolve()
    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(custom_workspace))

    settings = load_settings()

    assert settings.workspace == custom_workspace
    assert settings.db_path == (custom_workspace / "data" / "app.db").resolve()


def test_settings_respects_database_path_environment_variable(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    clear_path_env(monkeypatch)
    custom_workspace = (tmp_path / "workspace-alt").resolve()
    custom_db = (tmp_path / "custom-db" / "bookkeeping.sqlite").resolve()
    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(custom_workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(custom_db))

    settings = load_settings()

    assert settings.workspace == custom_workspace
    assert settings.db_path == custom_db


def test_cli_and_migrations_use_same_database_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    clear_path_env(monkeypatch)
    custom_workspace = (tmp_path / "workspace-from-env").resolve()
    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(custom_workspace))

    migrate_module = load_migrate_module()
    assert migrate_module.run_migrations() == 0
    capsys.readouterr()

    assert command_health() == 0
    payload = json.loads(capsys.readouterr().out)
    expected_db = (custom_workspace / "data" / "app.db").resolve()

    assert Path(payload["db_path"]) == expected_db
    assert "schema_migrations" in payload["tables"]
    assert expected_db.exists()


def test_alternate_workspace_and_database_path_in_temp_directory(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    clear_path_env(monkeypatch)
    custom_workspace = (tmp_path / "workspace-alt").resolve()
    custom_db = (tmp_path / "databases" / "alt.sqlite").resolve()
    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(custom_workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(custom_db))

    migrate_module = load_migrate_module()
    assert migrate_module.run_migrations() == 0
    capsys.readouterr()

    assert command_health() == 0
    payload = json.loads(capsys.readouterr().out)

    assert Path(payload["workspace"]) == custom_workspace
    assert Path(payload["db_path"]) == custom_db
    assert custom_workspace.exists()
    assert custom_db.exists()
    assert "schema_migrations" in payload["tables"]


def test_invalid_or_unwritable_db_path_fails_with_actionable_error(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    def deny_mkdir(*_args, **_kwargs):
        raise PermissionError("blocked for test")

    monkeypatch.setattr(Path, "mkdir", deny_mkdir)

    with pytest.raises(RuntimeError, match="UK_ACCOUNTING_DB_PATH"):
        ensure_db_parent(tmp_path / "blocked" / "app.db")
