from __future__ import annotations

import json
from argparse import Namespace
from pathlib import Path

import pytest

from tests.test_matching_pipeline import add_transaction, setup_db
from uk_accounting.cli.main import command_mtd_it_prepare, command_sole_trader_enable


def test_cli_sole_trader_and_mtd_it(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    db_path = setup_db(tmp_path)
    capsys.readouterr()
    workspace = tmp_path / "workspace"
    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))

    assert command_sole_trader_enable(
        Namespace(
            legal_name="Jane Example",
            trading_name="Example Services",
            utr="1234567890",
            nino="QQ123456C",
        )
    ) == 0
    capsys.readouterr()

    add_transaction(db_path, transaction_id="txn-cli-mtd-1", booking_date="2026-04-15", amount_minor=8000)
    output_dir = tmp_path / "mtd-it-cli"
    assert command_mtd_it_prepare(Namespace(tax_year_start=2026, output_dir=str(output_dir))) == 0
    payload = json.loads(capsys.readouterr().out)
    assert Path(payload["quarterly_update"]).exists()
