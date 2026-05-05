from __future__ import annotations

import sqlite3
from pathlib import Path

from tests.test_review_queue import prepare_unresolved_state
from tests.test_matching_pipeline import setup_db
from uk_accounting.engine.dashboards.operations import (
    export_browser,
    filing_status_dashboard,
    integration_health_dashboard,
    unresolved_work_dashboard,
)
from uk_accounting.engine.hmrc.vat_integration import sync_hmrc_vat_obligations
from uk_accounting.engine.review_queue.layer import refresh_review_queue


def test_unresolved_work_dashboard(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    prepare_unresolved_state(db_path)
    refresh_review_queue(db_path)

    dashboard = unresolved_work_dashboard(db_path)
    assert dashboard["open_review_cases"] > 0
    assert dashboard["unmatched_transactions"] >= 1
    assert dashboard["unmatched_documents"] >= 1


def test_filing_status_dashboard(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO filing_obligation (
                obligation_id, obligation_type, period_key, due_date, status, source
            ) VALUES
                ('obl-1', 'vat_return', '2026-Q1', '2026-05-07', 'open', 'manual'),
                ('obl-2', 'corporation_tax_return', '2026', '2026-12-31', 'due_soon', 'manual')
            """
        )
        conn.commit()

    dashboard = filing_status_dashboard(db_path)
    statuses = {row["status"] for row in dashboard["status_counts"]}
    assert "open" in statuses
    assert "due_soon" in statuses
    assert len(dashboard["due_obligations"]) == 2


def test_export_browser_lists_files(tmp_path: Path) -> None:
    export_dir = tmp_path / "exports"
    export_dir.mkdir(parents=True, exist_ok=True)
    (export_dir / "a.json").write_text("{}", encoding="utf-8")
    (export_dir / "b.csv").write_text("x,y\n1,2\n", encoding="utf-8")

    files = export_browser(export_dir)
    assert len(files) == 2
    assert any(item["path"].endswith("a.json") for item in files)


def test_integration_health_dashboard(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    sync_hmrc_vat_obligations(db_path)
    dashboard = integration_health_dashboard(db_path)
    assert dashboard["status_counts"]
