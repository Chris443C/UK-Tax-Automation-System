"""Filesystem and workspace path helpers.

Recommended save path in your repo:
    src/uk_accounting/storage/files.py
"""

from __future__ import annotations

from pathlib import Path


DEFAULT_WORKSPACE = Path("workspace")


def resolve_workspace(workspace: str | Path | None = None) -> Path:
    """Resolve the workspace root path."""
    path = Path(workspace) if workspace else DEFAULT_WORKSPACE
    return path.resolve()


def ensure_workspace(workspace: str | Path | None = None) -> Path:
    """Ensure the workspace exists and return its resolved path."""
    resolved = resolve_workspace(workspace)
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


def workspace_path(*parts: str, workspace: str | Path | None = None) -> Path:
    """Build a path under the workspace root."""
    return ensure_workspace(workspace).joinpath(*parts)


def entity_dir(workspace: str | Path | None = None) -> Path:
    return workspace_path("00-entity", workspace=workspace)


def intake_dir(workspace: str | Path | None = None) -> Path:
    return workspace_path("01-intake", workspace=workspace)


def normalized_dir(workspace: str | Path | None = None) -> Path:
    return workspace_path("02-normalized", workspace=workspace)


def ledger_dir(workspace: str | Path | None = None) -> Path:
    return workspace_path("03-ledger", workspace=workspace)


def status_dir(workspace: str | Path | None = None) -> Path:
    return workspace_path("04-status", workspace=workspace)


def deliverables_dir(workspace: str | Path | None = None) -> Path:
    return workspace_path("05-deliverables", workspace=workspace)


def knowledge_base_dir(workspace: str | Path | None = None) -> Path:
    return workspace_path("06-knowledge-base", workspace=workspace)


def planning_dir(workspace: str | Path | None = None) -> Path:
    return workspace_path(".planning", workspace=workspace)


def data_dir(workspace: str | Path | None = None) -> Path:
    return workspace_path("data", workspace=workspace)


def logs_dir(workspace: str | Path | None = None) -> Path:
    return workspace_path("logs", workspace=workspace)


def temp_dir(workspace: str | Path | None = None) -> Path:
    return workspace_path("temp", workspace=workspace)


def db_path(workspace: str | Path | None = None) -> Path:
    """Return the standard SQLite DB path under the workspace."""
    return data_dir(workspace) / "app.db"


def ensure_standard_subdirs(workspace: str | Path | None = None) -> list[Path]:
    """Ensure the main workspace subdirectories exist and return them."""
    dirs = [
        entity_dir(workspace),
        intake_dir(workspace),
        normalized_dir(workspace),
        ledger_dir(workspace),
        status_dir(workspace),
        deliverables_dir(workspace),
        knowledge_base_dir(workspace),
        planning_dir(workspace),
        data_dir(workspace),
        logs_dir(workspace),
        temp_dir(workspace),
    ]
    for path in dirs:
        path.mkdir(parents=True, exist_ok=True)
    return dirs
