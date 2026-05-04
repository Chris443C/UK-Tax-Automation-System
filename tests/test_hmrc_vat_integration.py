from __future__ import annotations

import sqlite3
from pathlib import Path

from tests.test_matching_pipeline import setup_db
from uk_accounting.engine.hmrc.vat_integration import hmrc_vat_status, submit_vat_return, sync_hmrc_vat_obligations


def test_hmrc_vat_sync_and_status(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    result = sync_hmrc_vat_obligations(db_path)
    assert result["obligations_synced"] == 2

    obligations = hmrc_vat_status(db_path)
    assert len(obligations) == 2
    assert obligations[0]["obligation_type"] == "vat_return"


def test_hmrc_vat_submission_control_and_logging(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    sync_hmrc_vat_obligations(db_path)

    blocked = submit_vat_return(
        db_path,
        obligation_id="hmrc-q1-2026",
        submitted_by="tester",
        confirm=False,
    )
    assert blocked["submitted"] is False

    success = submit_vat_return(
        db_path,
        obligation_id="hmrc-q1-2026",
        submitted_by="tester",
        confirm=True,
    )
    assert success["submitted"] is True

    with sqlite3.connect(db_path) as conn:
        obligation = conn.execute(
            "SELECT status, reference FROM filing_obligation WHERE obligation_id = 'hmrc-q1-2026'"
        ).fetchone()
        signal_count = conn.execute(
            "SELECT COUNT(*) FROM signal WHERE signal_type = 'hmrc_vat_submission'"
        ).fetchone()[0]

    assert obligation[0] == "submitted"
    assert obligation[1].startswith("HMRC-")
    assert signal_count >= 1
