from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from tests.test_matching_pipeline import setup_db
from uk_accounting.engine.hmrc.sandbox_client import (
    HMRCSandboxFetchRequest,
    StaticHMRCSandboxClient,
    map_hmrc_obligation,
)
from uk_accounting.engine.hmrc.vat_integration import hmrc_vat_status, sync_hmrc_vat_obligations


def test_hmrc_sandbox_response_mapping() -> None:
    mapped = map_hmrc_obligation(
        {
            "periodKey": "2026-Q3",
            "due": "2026-11-07",
            "status": "O",
        }
    )
    assert mapped["obligation_type"] == "vat_return"
    assert mapped["period_key"] == "2026-Q3"
    assert mapped["due_date"] == "2026-11-07"
    assert mapped["status"] == "open"
    assert mapped["source"] == "hmrc_sandbox_adapter"


def test_hmrc_sandbox_sync_uses_adapter_client(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    client = StaticHMRCSandboxClient(
        payload=[
            {
                "periodKey": "2026-Q4",
                "due": "2027-02-07",
                "status": "O",
            }
        ]
    )
    payload = sync_hmrc_vat_obligations(
        db_path,
        mode="sandbox",
        sandbox_client=client,
        environ={
            "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_ID": "sandbox-id",
            "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_SECRET": "sandbox-secret",
        },
    )
    assert payload["mode"] == "sandbox"
    assert payload["obligations_synced"] == 1
    assert isinstance(client.last_request, HMRCSandboxFetchRequest)

    rows = hmrc_vat_status(db_path)
    assert len(rows) == 1
    assert rows[0]["source"] == "hmrc_sandbox_adapter"


def test_hmrc_mock_mode_remains_default_offline_safe(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    payload = sync_hmrc_vat_obligations(db_path)
    assert payload["mode"] == "mock"
    assert payload["obligations_synced"] == 2
    rows = hmrc_vat_status(db_path)
    assert rows[0]["source"] == "hmrc_mock"


def test_hmrc_live_sync_remains_gated_by_default(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    payload = sync_hmrc_vat_obligations(
        db_path,
        mode="live",
        environ={
            "UK_ACCOUNTING_HMRC_LIVE_CLIENT_ID": "live-id",
            "UK_ACCOUNTING_HMRC_LIVE_CLIENT_SECRET": "live-secret",
        },
    )
    assert payload["mode"] == "live"
    assert payload["disabled"] is True
    assert payload["obligations_synced"] == 0


def test_hmrc_sync_payload_does_not_leak_secret_values(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    payload = sync_hmrc_vat_obligations(
        db_path,
        mode="sandbox",
        environ={
            "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_ID": "super-secret-client-id",
            "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_SECRET": "super-secret-client-secret",
        },
    )
    serialized = json.dumps(payload)
    assert "super-secret-client-id" not in serialized
    assert "super-secret-client-secret" not in serialized

    with sqlite3.connect(db_path) as conn:
        sources = [row[0] for row in conn.execute("SELECT source FROM filing_obligation").fetchall()]
    assert all("secret" not in value.lower() for value in sources)
