from __future__ import annotations

import json
from argparse import Namespace
from pathlib import Path

from tests.helpers import load_migrate_module
from uk_accounting.cli.main import command_import_csv
from uk_accounting.engine.query.transactions import list_transactions


def setup_env(monkeypatch, tmp_path: Path) -> Path:
    workspace = tmp_path / "workspace"
    db_path = workspace / "data" / "app.db"
    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))
    module = load_migrate_module()
    assert module.run_migrations() == 0
    return db_path


def test_bank_adapter_import_lloyds(monkeypatch, tmp_path: Path, capsys) -> None:
    db_path = setup_env(monkeypatch, tmp_path)
    capsys.readouterr()

    csv_path = tmp_path / "lloyds.csv"
    csv_path.write_text(
        "Date,Currency,Money In,Money Out,Description,Reference,Balance\n"
        "10/01/2026,GBP,500.00,,Client Payment,INV-500,1500.00\n",
        encoding="utf-8",
    )

    args = Namespace(
        csv_path=str(csv_path),
        booking_date=None,
        amount=None,
        amount_in=None,
        amount_out=None,
        currency=None,
        description=None,
        reference=None,
        counterparty_name=None,
        value_date=None,
        balance_after=None,
        adapter="lloyds",
        source_account_id="lloyds_main",
        source_account_type="bank",
        date_format=None,
    )
    assert command_import_csv(args) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["normalized_inserted"] == 1

    rows = list_transactions(db_path, limit=10)
    assert rows[0]["amount"] == "500.00"
    assert rows[0]["booking_date"] == "2026-01-10"


def test_semicolon_layout_parsing(monkeypatch, tmp_path: Path, capsys) -> None:
    db_path = setup_env(monkeypatch, tmp_path)
    capsys.readouterr()

    csv_path = tmp_path / "semicolon.csv"
    csv_path.write_text(
        "booking_date;amount;currency;description;reference;counterparty_name;value_date;balance_after\n"
        "11/01/2026;-45.25;GBP;Fee;FEE-1;Bank;11/01/2026;1454.75\n",
        encoding="utf-8",
    )
    args = Namespace(
        csv_path=str(csv_path),
        booking_date=None,
        amount=None,
        amount_in=None,
        amount_out=None,
        currency=None,
        description=None,
        reference=None,
        counterparty_name=None,
        value_date=None,
        balance_after=None,
        adapter="semicolon_generic",
        source_account_id="generic",
        source_account_type="bank",
        date_format=None,
    )
    assert command_import_csv(args) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["normalized_inserted"] == 1
    rows = list_transactions(db_path, limit=10)
    assert rows[0]["booking_date"] == "2026-01-11"


def test_import_deduplication_skips_duplicate_fingerprints(monkeypatch, tmp_path: Path, capsys) -> None:
    db_path = setup_env(monkeypatch, tmp_path)
    capsys.readouterr()

    csv_content = (
        "booking_date,amount,currency,description,reference,counterparty_name,value_date,balance_after\n"
        "2026-01-12,100.00,GBP,Payment,REF-DEDUP,Client,2026-01-12,1554.75\n"
    )
    first_path = tmp_path / "dedup-a.csv"
    second_path = tmp_path / "dedup-b.csv"
    first_path.write_text(csv_content, encoding="utf-8")
    second_path.write_text(csv_content, encoding="utf-8")

    base_args = {
        "booking_date": "booking_date",
        "amount": "amount",
        "amount_in": None,
        "amount_out": None,
        "currency": "currency",
        "description": "description",
        "reference": "reference",
        "counterparty_name": "counterparty_name",
        "value_date": "value_date",
        "balance_after": "balance_after",
        "adapter": None,
        "source_account_id": "generic",
        "source_account_type": "bank",
        "date_format": "%Y-%m-%d",
    }

    args1 = Namespace(csv_path=str(first_path), **base_args)
    args2 = Namespace(csv_path=str(second_path), **base_args)

    assert command_import_csv(args1) == 0
    first_payload = json.loads(capsys.readouterr().out)
    assert first_payload["normalized_inserted"] == 1

    assert command_import_csv(args2) == 0
    second_payload = json.loads(capsys.readouterr().out)
    assert second_payload["normalized_inserted"] == 0

    rows = list_transactions(db_path, limit=10)
    assert len(rows) == 1
