from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

import pytest

from tests.test_matching_pipeline import add_transaction, setup_db
from uk_accounting.engine.automation.advanced import (
    generate_accountant_question_pack,
    mock_open_banking_transactions,
    open_banking_connector_status,
    run_anomaly_scan,
    suggest_reference_matches,
)
from uk_accounting.engine.integrations.readiness import IntegrationConfigError, sandbox_tests_enabled


def test_open_banking_connector_status() -> None:
    connectors = open_banking_connector_status()
    assert connectors
    assert connectors[0]["mode"] == "mock"


def test_open_banking_mock_transactions_fixture_is_deterministic() -> None:
    fixture_path = Path("tests/fixtures/open_banking/mock_transactions.json")
    expected = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert mock_open_banking_transactions() == expected


def test_open_banking_sandbox_mode_requires_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("UK_ACCOUNTING_OPEN_BANKING_SANDBOX_CLIENT_ID", raising=False)
    monkeypatch.delenv("UK_ACCOUNTING_OPEN_BANKING_SANDBOX_CLIENT_SECRET", raising=False)
    with pytest.raises(IntegrationConfigError):
        open_banking_connector_status(mode="sandbox")


@pytest.mark.sandbox_opt_in
def test_open_banking_sandbox_status_opt_in(monkeypatch: pytest.MonkeyPatch) -> None:
    if not sandbox_tests_enabled(os.environ):
        pytest.skip("Sandbox tests are disabled. Set UK_ACCOUNTING_ENABLE_SANDBOX_TESTS=1 to enable.")
    monkeypatch.setenv("UK_ACCOUNTING_OPEN_BANKING_SANDBOX_CLIENT_ID", "sandbox-client-id")
    monkeypatch.setenv("UK_ACCOUNTING_OPEN_BANKING_SANDBOX_CLIENT_SECRET", "sandbox-client-secret")
    payload = open_banking_connector_status(mode="sandbox")
    assert payload[0]["mode"] == "sandbox"
    assert payload[0]["status"] == "connected"


def test_anomaly_scan_and_reference_suggestions(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    add_transaction(db_path, transaction_id="txn-auto-1", booking_date="2026-01-10", amount_minor=1000, description="Coffee", reference="A1")
    add_transaction(db_path, transaction_id="txn-auto-2", booking_date="2026-01-11", amount_minor=1200, description="Coffee", reference="B2")
    add_transaction(db_path, transaction_id="txn-auto-3", booking_date="2026-01-12", amount_minor=200000, description="Large transfer", reference="BIG")

    anomaly_payload = run_anomaly_scan(db_path)
    assert anomaly_payload["signals_created"] >= 1

    suggestions = suggest_reference_matches(db_path)
    assert suggestions
    assert suggestions[0]["description"] == "coffee"


def test_accountant_question_pack_generation(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO review_case (
                review_case_id, entity_type, entity_id, severity, issue_type, title, created_at, status
            ) VALUES ('rq-auto-1', 'transaction', 'txn-1', 'medium', 'manual_check', 'Manual check required', CURRENT_TIMESTAMP, 'open')
            """
        )
        conn.commit()

    output_dir = tmp_path / "questions"
    outputs = generate_accountant_question_pack(db_path, output_dir)
    payload = json.loads(Path(outputs["question_pack"]).read_text(encoding="utf-8"))
    assert payload["questions"]
