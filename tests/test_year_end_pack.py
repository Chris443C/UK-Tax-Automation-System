from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from tests.test_matching_pipeline import setup_db
from uk_accounting.engine.year_end.pack import build_year_end_pack


def seed_year_end_data(db_path: Path) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO director_loan_entry (
                director_loan_entry_id, transaction_id, director_name, movement_type, amount, currency, effective_date, review_required
            ) VALUES ('dle-1', 'txn-ye-1', 'Director A', 'loan_to_director', 500.00, 'GBP', '2026-03-31', 0)
            """
        )
        conn.execute(
            """
            INSERT INTO dividend_entry (
                dividend_entry_id, declaration_date, payment_date, shareholder_name, amount, currency, status
            ) VALUES ('div-1', '2026-03-15', '2026-03-20', 'Director A', 1000.00, 'GBP', 'paid')
            """
        )
        conn.execute(
            """
            INSERT INTO ledger_entry (
                ledger_entry_id, transaction_id, category, category_source, tax_treatment, vat_treatment, evidence_status, review_status, capital_asset_flag
            ) VALUES ('led-ye-1', 'txn-ye-2', 'equipment', 'manual_review', 'capital', 'outside_scope', 'sufficient', 'not_required', 1)
            """
        )
        conn.commit()


def test_year_end_pack_generation(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    seed_year_end_data(db_path)

    output_dir = tmp_path / "year-end-pack"
    outputs = build_year_end_pack(db_path, output_dir)

    for path in outputs.values():
        assert Path(path).exists()

    director_loans = json.loads(Path(outputs["director_loan_register"]).read_text(encoding="utf-8"))
    dividends = json.loads(Path(outputs["dividend_register"]).read_text(encoding="utf-8"))
    fixed_assets = json.loads(Path(outputs["fixed_asset_schedule"]).read_text(encoding="utf-8"))
    questions = json.loads(Path(outputs["year_end_questions"]).read_text(encoding="utf-8"))
    corp_tax = json.loads(Path(outputs["corporation_tax_visibility"]).read_text(encoding="utf-8"))

    assert director_loans[0]["director_name"] == "Director A"
    assert dividends[0]["shareholder_name"] == "Director A"
    assert fixed_assets[0]["category"] == "equipment"
    assert questions["questions"]
    assert "tax_treatment_summary" in corp_tax
