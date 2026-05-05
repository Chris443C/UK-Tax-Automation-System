from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pytest

from tests.test_matching_pipeline import setup_db
from uk_accounting.engine.integrations.readiness import IntegrationConfigError, sandbox_tests_enabled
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


def test_hmrc_sandbox_mode_requires_credentials(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    with pytest.raises(IntegrationConfigError):
        sync_hmrc_vat_obligations(
            db_path,
            mode="sandbox",
            environ={},
        )


def test_hmrc_submission_dry_run_before_execute(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    sync_hmrc_vat_obligations(db_path)
    dry_run = submit_vat_return(
        db_path,
        obligation_id="hmrc-q1-2026",
        submitted_by="qa",
        confirm=True,
        mode="sandbox",
        execute_submission=False,
        environ={
            "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_ID": "sandbox-id",
            "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_SECRET": "sandbox-secret",
        },
    )
    assert dry_run["submitted"] is False
    assert dry_run["dry_run"] is True


@pytest.mark.sandbox_opt_in
def test_hmrc_sandbox_sync_opt_in(tmp_path: Path) -> None:
    if not sandbox_tests_enabled(os.environ):
        pytest.skip("Sandbox tests are disabled. Set UK_ACCOUNTING_ENABLE_SANDBOX_TESTS=1 to enable.")
    db_path = setup_db(tmp_path)
    payload = sync_hmrc_vat_obligations(
        db_path,
        mode="sandbox",
        environ={
            "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_ID": "sandbox-id",
            "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_SECRET": "sandbox-secret",
        },
    )
    assert payload["mode"] == "sandbox"
    assert payload["obligations_synced"] == 2
