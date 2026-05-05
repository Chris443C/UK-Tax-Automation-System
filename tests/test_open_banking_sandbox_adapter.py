from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.test_matching_pipeline import setup_db
from uk_accounting.engine.automation.advanced import import_open_banking_transactions
from uk_accounting.engine.integrations.readiness import IntegrationConfigError
from uk_accounting.engine.open_banking.sandbox_connector import (
    OpenBankingHandshakeRequest,
    StaticOpenBankingSandboxConnector,
    map_sandbox_transaction_to_import_record,
    mock_open_banking_payload,
)
from uk_accounting.engine.query.transactions import list_transactions


def test_open_banking_sandbox_handshake_uses_connector_abstraction() -> None:
    connector = StaticOpenBankingSandboxConnector()
    payload = connector.handshake_status(OpenBankingHandshakeRequest(provider="open_banking_sandbox"))
    assert payload["status"] == "connected"
    assert connector.last_handshake_request is not None


def test_open_banking_sandbox_mapping_to_import_record() -> None:
    payload = mock_open_banking_payload()[0]
    record = map_sandbox_transaction_to_import_record(
        payload,
        imported_at="2026-05-05T00:00:00Z",
        source_account_id="open_banking_sandbox",
        source_account_type="bank_feed",
    )
    assert record["normalized"]["currency"] == "GBP"
    assert record["normalized"]["amount_minor"] == -5025
    assert record["normalized"]["source_account_id"] == "open_banking_sandbox"


def test_open_banking_import_into_normalized_transaction_flow(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    payload = import_open_banking_transactions(db_path, mode="mock")
    assert payload["normalized_inserted"] == 2

    rows = list_transactions(db_path=db_path, limit=50)
    assert len(rows) == 2
    assert {row["currency"] for row in rows} == {"GBP"}


def test_open_banking_fixture_is_deterministic() -> None:
    fixture_path = Path("tests/fixtures/open_banking/sandbox_payload.json")
    expected = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert mock_open_banking_payload() == expected


def test_open_banking_sandbox_mode_requires_credentials(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    with pytest.raises(IntegrationConfigError):
        import_open_banking_transactions(db_path, mode="sandbox", environ={})


def test_open_banking_live_import_remains_gated_by_default(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    payload = import_open_banking_transactions(
        db_path,
        mode="live",
        environ={
            "UK_ACCOUNTING_OPEN_BANKING_LIVE_CLIENT_ID": "live-id",
            "UK_ACCOUNTING_OPEN_BANKING_LIVE_CLIENT_SECRET": "live-secret",
        },
    )
    assert payload["disabled"] is True
    assert payload["mode"] == "live"
