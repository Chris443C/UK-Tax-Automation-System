from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest


def _powershell_executable() -> str | None:
    return shutil.which("pwsh") or shutil.which("powershell")


def _script_command(shell: str, script_path: Path, workspace_path: Path, *, enable: bool) -> list[str]:
    command = [shell, "-NoProfile", "-File", str(script_path), "-WorkspacePath", str(workspace_path)]
    if Path(shell).name.lower().startswith("powershell"):
        command = [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script_path), "-WorkspacePath", str(workspace_path)]
    if enable:
        command.append("-EnableSandboxSmoke")
    return command


def test_sandbox_smoke_requires_explicit_opt_in(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[1]
    script_path = repo_root / "scripts" / "integration-sandbox-smoke.ps1"
    shell = _powershell_executable()
    assert shell is not None

    command = _script_command(shell, script_path, tmp_path / "smoke", enable=False)
    result = subprocess.run(command, cwd=repo_root, capture_output=True, text=True, check=False)
    assert result.returncode != 0
    assert "Sandbox smoke is disabled" in (result.stderr + result.stdout)


@pytest.mark.integration_sandbox_smoke
def test_sandbox_integration_smoke_runner_opt_in(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if os.environ.get("UK_ACCOUNTING_ENABLE_SANDBOX_SMOKE") != "1":
        pytest.skip("Sandbox integration smoke disabled by default. Set UK_ACCOUNTING_ENABLE_SANDBOX_SMOKE=1.")

    repo_root = Path(__file__).resolve().parents[1]
    script_path = repo_root / "scripts" / "integration-sandbox-smoke.ps1"
    shell = _powershell_executable()
    assert shell is not None

    monkeypatch.setenv("UK_ACCOUNTING_ENABLE_SANDBOX_SMOKE", "1")
    command = _script_command(shell, script_path, tmp_path / "smoke", enable=True)
    result = subprocess.run(command, cwd=repo_root, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr or result.stdout

    payload = json.loads(result.stdout)
    assert payload["hmrc_sync"]["obligations_synced"] == 2
    assert payload["hmrc_dry_run"]["dry_run"] is True
    assert payload["open_banking_import"]["normalized_inserted"] == 2
    assert Path(payload["summary_path"]).exists()
