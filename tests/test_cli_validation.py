from __future__ import annotations

import json
from argparse import Namespace
from pathlib import Path

import pytest

from tests.helpers import load_migrate_module
from uk_accounting.cli.main import command_import_csv, command_list_transactions
from uk_accounting.engine.ingestion.csv_import import CsvMapping, import_csv_transactions
from uk_accounting.storage.repositories import import_transaction_batch

FIXTURE_CSV = Path(__file__).resolve().parent / "fixtures" / "sample_transactions.csv"


def seed_transactions(db_path: Path) -> None:
    mapping = CsvMapping(
        booking_date="booking_date",
        amount="amount",
        currency="currency",
        description="description",
        reference="reference",
        counterparty_name="counterparty_name",
        value_date="value_date",
        balance_after="balance_after",
    )
    records = import_csv_transactions(FIXTURE_CSV, mapping)
    import_transaction_batch(records, db_path=db_path)


def setup_workspace(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    workspace = tmp_path / "workspace"
    db_path = workspace / "data" / "app.db"
    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))
    migrate_module = load_migrate_module()
    assert migrate_module.run_migrations() == 0
    seed_transactions(db_path)
    return db_path


def test_negative_limit_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    setup_workspace(monkeypatch, tmp_path)
    capsys.readouterr()

    args = Namespace(limit=-1, period=None, direction=None)
    assert command_list_transactions(args) == 2
    assert "--limit must be >= 0" in capsys.readouterr().err


def test_zero_limit_returns_empty_result_set(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    setup_workspace(monkeypatch, tmp_path)
    capsys.readouterr()

    args = Namespace(limit=0, period=None, direction=None)
    assert command_list_transactions(args) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["count"] == 0
    assert payload["transactions"] == []


def test_positive_limit_returns_bounded_results(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    setup_workspace(monkeypatch, tmp_path)
    capsys.readouterr()

    args = Namespace(limit=2, period=None, direction=None)
    assert command_list_transactions(args) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["count"] == 2


def test_invalid_csv_mapping_is_rejected_with_actionable_error(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    setup_workspace(monkeypatch, tmp_path)
    capsys.readouterr()

    args = Namespace(
        csv_path=str(FIXTURE_CSV),
        booking_date="booking_date",
        amount="missing_column",
        currency="currency",
        description="description",
        reference="reference",
        counterparty_name="counterparty_name",
        value_date="value_date",
        balance_after="balance_after",
        source_account_id="default_account",
        source_account_type="bank",
        date_format="%Y-%m-%d",
    )
    assert command_import_csv(args) == 2
    err = capsys.readouterr().err
    assert "CSV mapping columns not found" in err
    assert "Available columns" in err


def test_blank_required_csv_mapping_fails_safely(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    setup_workspace(monkeypatch, tmp_path)
    capsys.readouterr()

    args = Namespace(
        csv_path=str(FIXTURE_CSV),
        booking_date="booking_date",
        amount="   ",
        currency="currency",
        description="description",
        reference="reference",
        counterparty_name="counterparty_name",
        value_date="value_date",
        balance_after="balance_after",
        source_account_id="default_account",
        source_account_type="bank",
        date_format="%Y-%m-%d",
    )
    assert command_import_csv(args) == 2
    assert "cannot be blank" in capsys.readouterr().err
