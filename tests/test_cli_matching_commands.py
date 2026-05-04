from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.test_matching_pipeline import add_document, add_transaction, setup_db
from uk_accounting.cli.main import (
    command_list_unmatched_documents,
    command_list_unmatched_transactions,
    command_match_documents,
)


def test_cli_matching_commands(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    db_path = setup_db(tmp_path)
    capsys.readouterr()
    workspace = tmp_path / "workspace"
    add_transaction(db_path, transaction_id="txn-cli-1", booking_date="2026-01-10", amount_minor=10000)
    add_transaction(db_path, transaction_id="txn-cli-2", booking_date="2026-01-11", amount_minor=20000)
    add_document(
        db_path,
        document_id="doc-cli-1",
        invoice_date="2026-01-10",
        gross_amount="100.00",
    )

    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))

    assert command_match_documents() == 0
    match_payload = json.loads(capsys.readouterr().out)
    assert match_payload["matched"] >= 1

    assert command_list_unmatched_transactions() == 0
    tx_payload = json.loads(capsys.readouterr().out)
    assert tx_payload["count"] >= 1

    assert command_list_unmatched_documents() == 0
    doc_payload = json.loads(capsys.readouterr().out)
    assert "documents" in doc_payload
