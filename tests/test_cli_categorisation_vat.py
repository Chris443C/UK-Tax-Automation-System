from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.test_matching_pipeline import add_transaction, setup_db
from uk_accounting.cli.main import command_categorise_vat, command_vat_summary


def test_cli_categorisation_and_vat_summary(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    db_path = setup_db(tmp_path)
    capsys.readouterr()
    workspace = tmp_path / "workspace"

    add_transaction(
        db_path,
        transaction_id="txn-cli-cat-1",
        booking_date="2026-01-10",
        amount_minor=-12000,
        counterparty_name="Amazon UK",
    )

    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))

    assert command_categorise_vat() == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["transactions_processed"] == 1

    assert command_vat_summary() == 0
    summary_payload = json.loads(capsys.readouterr().out)
    assert summary_payload["count"] >= 1
