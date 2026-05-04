from __future__ import annotations

import sqlite3
from pathlib import Path

from tests.test_matching_pipeline import add_transaction, setup_db
from uk_accounting.engine.categorisation.vat import run_categorisation_and_vat, vat_summary


def fetch_ledger_rows(db_path: Path) -> list[dict]:
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT transaction_id, category, category_source, tax_treatment, vat_treatment, review_status
            FROM ledger_entry
            ORDER BY transaction_id
            """
        ).fetchall()
    return [dict(row) for row in rows]


def fetch_vat_rows(db_path: Path) -> list[dict]:
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT ledger_entry_id, vat_treatment, vat_amount, recoverable_flag, review_required
            FROM vat_entry
            ORDER BY vat_entry_id
            """
        ).fetchall()
    return [dict(row) for row in rows]


def test_counterparty_rule_match_and_vat_mapping(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    add_transaction(
        db_path,
        transaction_id="txn-cat-1",
        booking_date="2026-01-10",
        amount_minor=-12000,
        counterparty_name="Amazon UK",
        description="Office purchase",
    )

    result = run_categorisation_and_vat(db_path)
    ledger = fetch_ledger_rows(db_path)
    vat = fetch_vat_rows(db_path)

    assert result["transactions_processed"] == 1
    assert ledger[0]["category"] == "office_supplies"
    assert ledger[0]["category_source"] == "counterparty_rule"
    assert vat[0]["vat_treatment"] == "standard_input"
    assert vat[0]["recoverable_flag"] == 1


def test_keyword_rule_match_and_precedence_over_fallback(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    add_transaction(
        db_path,
        transaction_id="txn-cat-2",
        booking_date="2026-01-10",
        amount_minor=-3600,
        description="Monthly software subscription",
    )

    run_categorisation_and_vat(db_path)
    ledger = fetch_ledger_rows(db_path)
    assert ledger[0]["category"] == "software"
    assert ledger[0]["category_source"] == "keyword_rule"


def test_counterparty_rule_takes_precedence_over_keyword_rule(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    add_transaction(
        db_path,
        transaction_id="txn-cat-3",
        booking_date="2026-01-10",
        amount_minor=-5000,
        counterparty_name="Amazon Services",
        description="software subscription",
    )

    run_categorisation_and_vat(db_path)
    ledger = fetch_ledger_rows(db_path)
    assert ledger[0]["category_source"] == "counterparty_rule"
    assert ledger[0]["category"] == "office_supplies"


def test_fallback_category_marks_review_required(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    add_transaction(
        db_path,
        transaction_id="txn-cat-4",
        booking_date="2026-01-10",
        amount_minor=-1100,
        counterparty_name="Unknown Vendor",
        description="misc spend",
    )

    result = run_categorisation_and_vat(db_path)
    ledger = fetch_ledger_rows(db_path)
    vat = fetch_vat_rows(db_path)

    assert ledger[0]["category"] == "uncategorised"
    assert ledger[0]["review_status"] == "required"
    assert vat[0]["vat_treatment"] == "mixed_review"
    assert vat[0]["review_required"] == 1
    assert result["review_required"] == 1


def test_vat_summary_output_calculations(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    add_transaction(
        db_path,
        transaction_id="txn-cat-5a",
        booking_date="2026-01-10",
        amount_minor=-12000,
        counterparty_name="Amazon UK",
    )
    add_transaction(
        db_path,
        transaction_id="txn-cat-5b",
        booking_date="2026-01-11",
        amount_minor=24000,
        counterparty_name="Client Payment Ltd",
        description="Invoice settlement",
    )

    run_categorisation_and_vat(db_path)
    summary_rows = vat_summary(db_path)
    treatment_map = {row["vat_treatment"]: row for row in summary_rows}

    assert "standard_input" in treatment_map
    assert "standard_output" in treatment_map
    assert treatment_map["standard_input"]["entry_count"] == 1
    assert treatment_map["standard_output"]["entry_count"] == 1
