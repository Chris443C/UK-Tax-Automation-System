from __future__ import annotations

import json
from argparse import Namespace
from pathlib import Path

import pytest

from tests.helpers import load_migrate_module
from uk_accounting.cli.main import command_import_csv
from uk_accounting.engine.ingestion.csv_import import CsvMapping, import_csv_transactions
from uk_accounting.engine.query.transactions import list_transactions
from uk_accounting.storage.repositories import import_transaction_batch

FIXTURE_CSV = Path(__file__).resolve().parent / "fixtures" / "sample_transactions.csv"


def build_mapping() -> CsvMapping:
    return CsvMapping(
        booking_date="booking_date",
        amount="amount",
        currency="currency",
        description="description",
        reference="reference",
        counterparty_name="counterparty_name",
        value_date="value_date",
        balance_after="balance_after",
    )


def test_csv_import_parses_synthetic_fixture() -> None:
    records = import_csv_transactions(FIXTURE_CSV, build_mapping())
    assert len(records) == 3
    assert records[0]["normalized"]["currency"] == "GBP"
    assert records[0]["normalized"]["direction"] == "inflow"
    assert records[1]["normalized"]["direction"] == "outflow"


def test_csv_import_missing_file_fails() -> None:
    with pytest.raises(FileNotFoundError):
        import_csv_transactions("missing-file.csv", build_mapping())


def test_transaction_query_returns_expected_rows(tmp_path: Path) -> None:
    db_path = tmp_path / "workspace" / "data" / "app.db"
    migrate_module = load_migrate_module()
    assert migrate_module.run_migrations(db_path=str(db_path)) == 0

    records = import_csv_transactions(FIXTURE_CSV, build_mapping())
    result = import_transaction_batch(records, db_path=db_path)
    assert result["normalized_inserted"] == 3

    rows = list_transactions(db_path=db_path, limit=2)
    assert len(rows) == 2
    assert rows[0]["transaction_id"].startswith("txn_")

    q1_rows = list_transactions(db_path=db_path, period="2026-Q1", limit=10)
    assert len(q1_rows) == 2

    outflow_rows = list_transactions(db_path=db_path, direction="outflow", limit=10)
    assert len(outflow_rows) == 2


def test_end_to_end_csv_to_sqlite_ingestion(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    workspace = tmp_path / "workspace"
    db_path = workspace / "data" / "app.db"
    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))

    migrate_module = load_migrate_module()
    assert migrate_module.run_migrations() == 0
    capsys.readouterr()

    args = Namespace(
        csv_path=str(FIXTURE_CSV),
        booking_date="booking_date",
        amount="amount",
        currency="currency",
        description="description",
        reference="reference",
        counterparty_name="counterparty_name",
        value_date="value_date",
        balance_after="balance_after",
        source_account_id="main_bank",
        source_account_type="bank",
        date_format="%Y-%m-%d",
    )
    assert command_import_csv(args) == 0

    payload = json.loads(capsys.readouterr().out)
    assert payload["raw_inserted"] == 3
    assert payload["normalized_inserted"] == 3
    assert payload["db_path"] == str(db_path.resolve())

    rows = list_transactions(db_path=db_path, limit=10)
    assert len(rows) == 3
