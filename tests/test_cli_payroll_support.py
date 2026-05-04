from __future__ import annotations

import json
from argparse import Namespace
from pathlib import Path

import pytest

from tests.test_matching_pipeline import setup_db
from uk_accounting.cli.main import command_payroll_import_csv, command_payroll_reminders, command_payroll_review_summary


def test_cli_payroll_commands(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    db_path = setup_db(tmp_path)
    capsys.readouterr()
    workspace = tmp_path / "workspace"
    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))

    csv_path = tmp_path / "payroll.csv"
    csv_path.write_text(
        "pay_period,pay_date,employee_name,gross_pay,paye_amount,nic_amount,net_pay\n"
        "2026-04,2026-04-30,Alice,3000.00,600.00,300.00,2100.00\n",
        encoding="utf-8",
    )

    assert command_payroll_import_csv(Namespace(csv_path=str(csv_path))) == 0
    import_payload = json.loads(capsys.readouterr().out)
    assert import_payload["inserted"] == 1

    assert command_payroll_reminders(Namespace(period_key="2026-04")) == 0
    reminder_payload = json.loads(capsys.readouterr().out)
    assert reminder_payload["reminders_added"] == 2

    assert command_payroll_review_summary() == 0
    summary_payload = json.loads(capsys.readouterr().out)
    assert summary_payload["payroll_entries"] == 1
