"""Application settings and environment loading.

Recommended save path in your repo:
    src/uk_accounting/settings.py
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class AppSettings:
    workspace: Path
    db_path: Path
    environment: str = "development"


def _resolve_path(value: str | None, default: str) -> Path:
    raw = value or default
    return Path(raw).resolve()


def load_settings() -> AppSettings:
    workspace = _resolve_path(os.getenv("UK_ACCOUNTING_WORKSPACE"), "workspace")
    db_path = _resolve_path(os.getenv("UK_ACCOUNTING_DB_PATH"), str(workspace / "data" / "app.db"))
    environment = os.getenv("UK_ACCOUNTING_ENV", "development")
    return AppSettings(
        workspace=workspace,
        db_path=db_path,
        environment=environment,
    )
