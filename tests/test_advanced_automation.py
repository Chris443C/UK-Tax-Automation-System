from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from tests.test_matching_pipeline import add_transaction, setup_db
from uk_accounting.engine.automation.advanced import (
    generate_accountant_question_pack,
    open_banking_connector_status,
    run_anomaly_scan,
    suggest_reference_matches,
)


def test_open_banking_connector_status() -> None:
    connectors = open_banking_connector_status()
    assert connectors
    assert connectors[0]["mode"] == "offline_scaffold"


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
