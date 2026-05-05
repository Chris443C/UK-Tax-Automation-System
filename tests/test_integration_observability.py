from __future__ import annotations

import json
from pathlib import Path

from tests.test_matching_pipeline import setup_db
from uk_accounting.engine.automation.advanced import import_open_banking_transactions
from uk_accounting.engine.dashboards.operations import integration_health_dashboard
from uk_accounting.engine.hmrc.sandbox_client import HMRCSandboxClient, HMRCSandboxFetchRequest
from uk_accounting.engine.hmrc.vat_integration import submit_vat_return, sync_hmrc_vat_obligations


class FlakyHMRCSandboxClient(HMRCSandboxClient):
    def __init__(self) -> None:
        self.calls = 0

    def fetch_vat_obligations(self, request: HMRCSandboxFetchRequest) -> list[dict[str, str]]:
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError("transient adapter failure")
        return [
            {
                "obligation_id": "hmrc-flaky-1",
                "obligation_type": "vat_return",
                "period_key": "2026-Q4",
                "due_date": "2027-02-07",
                "status": "open",
                "source": "hmrc_sandbox_adapter",
            }
        ]


def test_hmrc_sync_retry_and_run_event_logging(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    payload = sync_hmrc_vat_obligations(
        db_path,
        mode="sandbox",
        sandbox_client=FlakyHMRCSandboxClient(),
        environ={
            "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_ID": "sandbox-id",
            "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_SECRET": "sandbox-secret",
        },
    )
    assert payload["obligations_synced"] == 1
    assert payload["retry_attempts"] == 2
    assert payload["run_event_id"].startswith("int_run_")


def test_hmrc_submit_idempotency_prevents_duplicates(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    sync_hmrc_vat_obligations(db_path)
    first = submit_vat_return(
        db_path,
        obligation_id="hmrc-q1-2026",
        submitted_by="qa",
        confirm=True,
    )
    assert first["submitted"] is True

    second = submit_vat_return(
        db_path,
        obligation_id="hmrc-q1-2026",
        submitted_by="qa",
        confirm=True,
    )
    assert second["submitted"] is False
    assert "Duplicate submission prevented" in second["reason"]


def test_open_banking_import_logs_observability_event(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    payload = import_open_banking_transactions(db_path, mode="mock")
    assert payload["normalized_inserted"] == 2
    assert payload["run_event_id"].startswith("int_run_")


def test_integration_health_dashboard_output(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    sync_hmrc_vat_obligations(db_path)
    import_open_banking_transactions(db_path, mode="mock")
    dashboard = integration_health_dashboard(db_path)
    assert dashboard["status_counts"]
    serialized = json.dumps(dashboard)
    assert "sandbox-secret" not in serialized
