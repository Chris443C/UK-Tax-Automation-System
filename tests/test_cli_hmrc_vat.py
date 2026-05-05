from __future__ import annotations

import json
from argparse import Namespace
from pathlib import Path

import pytest

from tests.test_matching_pipeline import setup_db
from uk_accounting.cli.main import command_hmrc_vat_status, command_hmrc_vat_submit, command_hmrc_vat_sync


def test_cli_hmrc_vat_commands(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    db_path = setup_db(tmp_path)
    capsys.readouterr()
    workspace = tmp_path / "workspace"
    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))

    assert command_hmrc_vat_sync(Namespace(mode=None)) == 0
    sync_payload = json.loads(capsys.readouterr().out)
    assert sync_payload["obligations_synced"] == 2

    assert command_hmrc_vat_status() == 0
    status_payload = json.loads(capsys.readouterr().out)
    assert status_payload["count"] == 2

    blocked_args = Namespace(
        obligation_id="hmrc-q1-2026",
        submitted_by="qa",
        confirm=False,
        mode=None,
        execute_submission=False,
    )
    assert command_hmrc_vat_submit(blocked_args) == 0
    blocked_payload = json.loads(capsys.readouterr().out)
    assert blocked_payload["submitted"] is False

    submit_args = Namespace(
        obligation_id="hmrc-q1-2026",
        submitted_by="qa",
        confirm=True,
        mode=None,
        execute_submission=False,
    )
    assert command_hmrc_vat_submit(submit_args) == 0
    submit_payload = json.loads(capsys.readouterr().out)
    assert submit_payload["submitted"] is True
