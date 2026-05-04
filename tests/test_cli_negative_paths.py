from __future__ import annotations

import sys
from pathlib import Path

import pytest

from uk_accounting.cli.main import build_parser, main as cli_main
from uk_accounting.engine.ingestion.csv_import import CsvMapping, import_csv_transactions


def test_cli_rejects_missing_required_csv_mapping_args(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["uk_accounting", "import-csv", "sample.csv"])
    with pytest.raises(SystemExit) as exc:
        cli_main()
    assert exc.value.code == 2


def test_cli_rejects_invalid_direction_choice() -> None:
    parser = build_parser()
    with pytest.raises(SystemExit) as exc:
        parser.parse_args(["list-transactions", "--direction", "sideways"])
    assert exc.value.code == 2


def test_csv_import_fails_for_invalid_mapping_column(tmp_path: Path) -> None:
    csv_path = tmp_path / "transactions.csv"
    csv_path.write_text(
        "booking_date,amount,currency\n2026-01-01,10.00,GBP\n",
        encoding="utf-8",
    )
    mapping = CsvMapping(
        booking_date="booking_date",
        amount="missing_amount_column",
        currency="currency",
    )
    with pytest.raises(KeyError):
        import_csv_transactions(csv_path, mapping)
