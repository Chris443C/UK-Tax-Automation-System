from __future__ import annotations

import sqlite3
from pathlib import Path

from tests.test_matching_pipeline import add_document, add_transaction, setup_db
from uk_accounting.engine.categorisation.vat import run_categorisation_and_vat
from uk_accounting.engine.matching.pipeline import run_matching_pipeline
from uk_accounting.engine.review_queue.layer import (
    list_review_cases,
    log_override,
    refresh_review_queue,
    update_review_case_status,
)


def prepare_unresolved_state(db_path: Path) -> None:
    add_transaction(db_path, transaction_id="txn-rq-1", booking_date="2026-01-10", amount_minor=10000)
    add_transaction(db_path, transaction_id="txn-rq-2", booking_date="2026-01-11", amount_minor=-1100, counterparty_name="Unknown Vendor")
    add_document(db_path, document_id="doc-rq-1", invoice_number="REF-LOW")
    add_document(db_path, document_id="doc-rq-2", invoice_date="2026-03-01", gross_amount="999.99")

    run_matching_pipeline(db_path)
    run_categorisation_and_vat(db_path)


def test_review_case_generation_and_classification(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    prepare_unresolved_state(db_path)

    result = refresh_review_queue(db_path)
    cases = list_review_cases(db_path)
    issue_types = {case["issue_type"] for case in cases}

    assert result["cases_touched"] > 0
    assert "unmatched_transaction" in issue_types
    assert "unmatched_document" in issue_types
    assert "vat_review_required" in issue_types


def test_review_case_status_tracking(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    prepare_unresolved_state(db_path)
    refresh_review_queue(db_path)

    cases = list_review_cases(db_path, status="open")
    assert cases
    case_id = cases[0]["review_case_id"]

    update_review_case_status(
        db_path,
        review_case_id=case_id,
        status="resolved",
        owner="qa-user",
        resolution_notes="Validated and resolved",
    )
    resolved = [case for case in list_review_cases(db_path, status="resolved") if case["review_case_id"] == case_id]
    assert resolved
    assert resolved[0]["owner"] == "qa-user"
    assert resolved[0]["resolution_notes"] == "Validated and resolved"


def test_override_logging(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)

    override_id = log_override(
        db_path,
        entity_type="transaction",
        entity_id="txn-override-1",
        field_name="category",
        old_value="uncategorised",
        new_value="office_supplies",
        changed_by="operator",
        reason="Reviewed invoice evidence",
    )
    assert override_id.startswith("override_")

    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT changed_by, reason FROM override_log WHERE override_id = ?",
            (override_id,),
        ).fetchone()
    assert row == ("operator", "Reviewed invoice evidence")
