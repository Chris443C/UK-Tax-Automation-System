from __future__ import annotations

import json
import sqlite3
from argparse import Namespace
from pathlib import Path

import pytest

from tests.test_matching_pipeline import add_transaction, setup_db
from uk_accounting.cli.main import (
    command_automation_anomaly_scan,
    command_automation_open_banking_import,
    command_automation_open_banking_mock_transactions,
    command_automation_open_banking_status,
    command_automation_question_pack,
    command_automation_reference_suggestions,
)


def test_cli_advanced_automation(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    db_path = setup_db(tmp_path)
    capsys.readouterr()
    workspace = tmp_path / "workspace"
    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))

    add_transaction(db_path, transaction_id="txn-cli-auto-1", booking_date="2026-01-10", amount_minor=1000, description="Coffee", reference="R1")
    add_transaction(db_path, transaction_id="txn-cli-auto-2", booking_date="2026-01-11", amount_minor=1200, description="Coffee", reference="R2")
    add_transaction(db_path, transaction_id="txn-cli-auto-3", booking_date="2026-01-12", amount_minor=150000, description="Large", reference="R3")

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO review_case (
                review_case_id, entity_type, entity_id, severity, issue_type, title, created_at, status
            ) VALUES ('rq-cli-auto-1', 'transaction', 'txn-cli-auto-1', 'medium', 'manual_check', 'Check this', CURRENT_TIMESTAMP, 'open')
            """
        )
        conn.commit()

    assert command_automation_open_banking_status() == 0
    connector_payload = json.loads(capsys.readouterr().out)
    assert connector_payload["connectors"]

    assert command_automation_open_banking_mock_transactions() == 0
    mock_payload = json.loads(capsys.readouterr().out)
    assert mock_payload["count"] == 2

    assert command_automation_open_banking_import(Namespace(mode="mock")) == 0
    import_payload = json.loads(capsys.readouterr().out)
    assert import_payload["normalized_inserted"] == 2

    assert command_automation_anomaly_scan() == 0
    anomaly_payload = json.loads(capsys.readouterr().out)
    assert anomaly_payload["signals_created"] >= 1

    assert command_automation_reference_suggestions() == 0
    json.loads(capsys.readouterr().out)

    output_dir = tmp_path / "auto-questions"
    assert command_automation_question_pack(Namespace(output_dir=str(output_dir))) == 0
    question_payload = json.loads(capsys.readouterr().out)
    assert Path(question_payload["question_pack"]).exists()
