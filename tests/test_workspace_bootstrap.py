from __future__ import annotations

from pathlib import Path

from uk_accounting.bootstrap_workspace import bootstrap_workspace


def test_workspace_bootstrap_creates_standard_layout(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    created_dirs, created_files, skipped_files = bootstrap_workspace(workspace)

    assert created_dirs
    assert created_files
    assert not skipped_files
    assert (workspace / "01-intake" / "bank-statements").exists()
    assert (workspace / "05-deliverables" / "exports").exists()
    assert (workspace / "data" / "app.db").exists()
    assert (workspace / "00-entity" / "entity.json").exists()


def test_workspace_bootstrap_is_idempotent(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    bootstrap_workspace(workspace)
    created_dirs, created_files, skipped_files = bootstrap_workspace(workspace)

    assert not created_dirs
    assert not created_files
    assert skipped_files
