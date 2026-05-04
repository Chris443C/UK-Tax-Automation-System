from __future__ import annotations

import sqlite3
from pathlib import Path

from tests.test_matching_pipeline import add_transaction, setup_db
from uk_accounting.engine.categorisation.counterparty_rules import (
    delete_counterparty_rule,
    list_counterparty_rules,
    upsert_counterparty_rule,
)
from uk_accounting.engine.categorisation.vat import run_categorisation_and_vat


def test_counterparty_rule_editor_and_pipeline_usage(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    counterparty_id = upsert_counterparty_rule(
        db_path,
        display_name="Special Vendor",
        default_category="software",
        default_vat_treatment="standard_input",
        notes="custom rule",
    )
    assert counterparty_id.startswith("cp_")

    rules = list_counterparty_rules(db_path)
    assert any(rule["display_name"] == "Special Vendor" for rule in rules)

    add_transaction(
        db_path,
        transaction_id="txn-rule-1",
        booking_date="2026-01-10",
        amount_minor=-2400,
        counterparty_name="Special Vendor UK",
        description="custom expense",
    )
    run_categorisation_and_vat(db_path)
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT category, category_source FROM ledger_entry WHERE transaction_id = 'txn-rule-1'"
        ).fetchone()
    assert row == ("software", "counterparty_rule")

    # Delete after use and ensure removed.
    deleted = delete_counterparty_rule(db_path, "Special Vendor")
    assert deleted == 1
    rules_after = list_counterparty_rules(db_path)
    assert not any(rule["display_name"] == "Special Vendor" for rule in rules_after)
