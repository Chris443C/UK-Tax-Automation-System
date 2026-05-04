from __future__ import annotations

import json
from argparse import Namespace
from pathlib import Path

import pytest

from tests.test_matching_pipeline import setup_db
from tests.test_year_end_pack import seed_year_end_data
from uk_accounting.cli.main import command_year_end_pack


def test_cli_year_end_pack(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    db_path = setup_db(tmp_path)
    capsys.readouterr()
    seed_year_end_data(db_path)
    workspace = tmp_path / "workspace"
    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))

    output_dir = tmp_path / "year-end-output"
    assert command_year_end_pack(Namespace(output_dir=str(output_dir))) == 0
    payload = json.loads(capsys.readouterr().out)
    assert Path(payload["outputs"]["director_loan_register"]).exists()
