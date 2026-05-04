from __future__ import annotations

import json
from argparse import Namespace
from pathlib import Path

import pytest

from tests.test_matching_pipeline import add_document, add_transaction, setup_db
from uk_accounting.cli.main import command_categorise_vat, command_export_pack, command_match_documents


def test_cli_export_pack(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    db_path = setup_db(tmp_path)
    capsys.readouterr()
    workspace = tmp_path / "workspace"
    add_transaction(
        db_path,
        transaction_id="txn-cli-exp-1",
        booking_date="2026-01-10",
        amount_minor=10000,
        counterparty_name="Client Ltd",
        reference="INV-CLI-1",
    )
    add_document(
        db_path,
        document_id="doc-cli-exp-1",
        invoice_date="2026-01-10",
        gross_amount="100.00",
        invoice_number="INV-CLI-1",
        supplier_name="Client Ltd",
    )

    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))

    assert command_match_documents() == 0
    capsys.readouterr()
    assert command_categorise_vat() == 0
    capsys.readouterr()

    output_dir = tmp_path / "exports-out"
    assert command_export_pack(Namespace(output_dir=str(output_dir))) == 0
    payload = json.loads(capsys.readouterr().out)
    assert Path(payload["outputs"]["transactions_csv"]).exists()
    assert Path(payload["outputs"]["vat_pack"]).exists()
