from __future__ import annotations

import json
from argparse import Namespace
from pathlib import Path

import pytest

from tests.test_review_queue import prepare_unresolved_state
from tests.test_matching_pipeline import setup_db
from uk_accounting.cli.main import (
    command_list_review_cases,
    command_log_override,
    command_refresh_review_queue,
    command_update_review_case,
)


def test_cli_review_queue_commands(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    db_path = setup_db(tmp_path)
    capsys.readouterr()
    workspace = tmp_path / "workspace"
    prepare_unresolved_state(db_path)

    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))

    assert command_refresh_review_queue() == 0
    capsys.readouterr()

    assert command_list_review_cases(Namespace(status=None)) == 0
    list_payload = json.loads(capsys.readouterr().out)
    assert list_payload["count"] > 0
    case_id = list_payload["cases"][0]["review_case_id"]

    assert command_update_review_case(
        Namespace(
            review_case_id=case_id,
            status="in_progress",
            owner="qa",
            resolution_notes="started",
        )
    ) == 0
    capsys.readouterr()

    assert command_log_override(
        Namespace(
            entity_type="transaction",
            entity_id="txn-cli-rq",
            field_name="category",
            old_value="uncategorised",
            new_value="office_supplies",
            changed_by="qa",
            reason="manual adjustment",
        )
    ) == 0
    override_payload = json.loads(capsys.readouterr().out)
    assert override_payload["override_id"].startswith("override_")
