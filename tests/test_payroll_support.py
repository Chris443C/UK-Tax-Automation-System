from __future__ import annotations

import sqlite3
from pathlib import Path

from tests.test_matching_pipeline import setup_db
from uk_accounting.engine.payroll.support import ensure_fps_eps_reminders, import_payroll_csv, payroll_review_summary


def test_payroll_import_and_review_tracking(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    csv_path = tmp_path / "payroll.csv"
    csv_path.write_text(
        "pay_period,pay_date,employee_name,gross_pay,paye_amount,nic_amount,net_pay\n"
        "2026-04,2026-04-30,Alice,3000.00,600.00,300.00,2100.00\n"
        "2026-04,2026-04-30,Bob,2500.00,0.00,250.00,2250.00\n",
        encoding="utf-8",
    )

    result = import_payroll_csv(csv_path, db_path)
    assert result["inserted"] == 2
    assert result["review_required"] == 1

    with sqlite3.connect(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM payroll_entry").fetchone()[0]
        review_cases = conn.execute(
            "SELECT COUNT(*) FROM review_case WHERE issue_type = 'payroll_evidence_partial'"
        ).fetchone()[0]
    assert count == 2
    assert review_cases == 1


def test_payroll_reminders_and_summary(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    reminder_result = ensure_fps_eps_reminders(db_path, "2026-04")
    assert reminder_result["reminders_added"] == 2

    summary = payroll_review_summary(db_path)
    assert summary["payroll_entries"] == 0
    assert summary["open_payroll_review_cases"] == 0
