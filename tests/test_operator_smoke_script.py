from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path


def test_operator_smoke_script_runs_end_to_end(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[1]
    script_path = repo_root / "scripts" / "operator-smoke.ps1"
    assert script_path.exists()

    workspace_path = tmp_path / "operator-smoke-workspace"
    shell = shutil.which("pwsh") or shutil.which("powershell")
    assert shell is not None, "PowerShell runtime is required for operator smoke test."

    command = [shell, "-NoProfile", "-File", str(script_path), "-WorkspacePath", str(workspace_path)]
    if Path(shell).name.lower().startswith("powershell"):
        command = [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script_path), "-WorkspacePath", str(workspace_path)]

    result = subprocess.run(
        command,
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr or result.stdout

    payload = json.loads(result.stdout)
    assert payload["commands"]["import_csv"]["normalized_inserted"] == 2
    assert payload["commands"]["intake_documents"]["registered"] == 2
    assert payload["commands"]["match_documents"]["matched"] == 0
    assert payload["commands"]["unmatched_transactions"]["count"] == 2
    assert payload["commands"]["unmatched_documents"]["count"] == 2

    outputs = payload["commands"]["export_pack"]["outputs"]
    for output_path in outputs.values():
        assert Path(output_path).exists()

    summary_path = Path(payload["outputs"]["summary_path"])
    assert summary_path.exists()
