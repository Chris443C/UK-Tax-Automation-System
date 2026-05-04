"""Application settings and environment loading.

Recommended save path in your repo:
    src/uk_accounting/settings.py
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_WORKSPACE = Path("workspace")
DEFAULT_DB_RELATIVE_PATH = Path("data") / "app.db"


@dataclass(slots=True)
class AppSettings:
    workspace: Path
    db_path: Path
    environment: str = "development"


def _resolve_path(value: str | Path | None, default: str | Path) -> Path:
    raw = value if value is not None else default
    return Path(raw).expanduser().resolve()


def resolve_workspace_path(workspace: str | Path | None = None) -> Path:
    workspace_value = workspace if workspace is not None else os.getenv("UK_ACCOUNTING_WORKSPACE")
    return _resolve_path(workspace_value, DEFAULT_WORKSPACE)


def resolve_db_path(
    workspace: str | Path | None = None,
    db_path: str | Path | None = None,
) -> Path:
    workspace_path = resolve_workspace_path(workspace)
    db_value = db_path if db_path is not None else os.getenv("UK_ACCOUNTING_DB_PATH")
    if db_value:
        return _resolve_path(db_value, DEFAULT_DB_RELATIVE_PATH)
    return (workspace_path / DEFAULT_DB_RELATIVE_PATH).resolve()


def ensure_workspace_path(workspace: str | Path | None = None) -> Path:
    workspace_path = resolve_workspace_path(workspace)
    workspace_path.mkdir(parents=True, exist_ok=True)
    return workspace_path


def ensure_db_parent(db_path: str | Path) -> Path:
    resolved = _resolve_path(db_path, DEFAULT_DB_RELATIVE_PATH)
    try:
        resolved.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise RuntimeError(
            f"Unable to create database directory for '{resolved}'. "
            "Set UK_ACCOUNTING_DB_PATH to a writable location."
        ) from exc
    return resolved


def load_settings() -> AppSettings:
    workspace = resolve_workspace_path()
    db_path = resolve_db_path(workspace=workspace)
    environment = os.getenv("UK_ACCOUNTING_ENV", "development")
    return AppSettings(
        workspace=workspace,
        db_path=db_path,
        environment=environment,
    )
