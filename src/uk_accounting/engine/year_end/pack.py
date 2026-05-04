from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from uk_accounting.storage.sqlite import connection


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _build_director_loan_register(db_path: str | Path) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                director_loan_entry_id,
                transaction_id,
                director_name,
                movement_type,
                amount,
                currency,
                effective_date,
                notes,
                review_required
            FROM director_loan_entry
            ORDER BY effective_date ASC, director_loan_entry_id ASC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def _build_dividend_register(db_path: str | Path) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                dividend_entry_id,
                declaration_date,
                payment_date,
                shareholder_name,
                amount,
                currency,
                status
            FROM dividend_entry
            ORDER BY declaration_date ASC, dividend_entry_id ASC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def _build_fixed_asset_schedule(db_path: str | Path) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                ledger_entry_id,
                transaction_id,
                category,
                tax_treatment,
                vat_treatment
            FROM ledger_entry
            WHERE capital_asset_flag = 1
            ORDER BY ledger_entry_id ASC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def _build_corporation_tax_visibility(db_path: str | Path) -> dict[str, Any]:
    with connection(db_path) as conn:
        summary = conn.execute(
            """
            SELECT
                tax_treatment,
                COUNT(*) AS entry_count
            FROM ledger_entry
            GROUP BY tax_treatment
            ORDER BY tax_treatment ASC
            """
        ).fetchall()
    return {"tax_treatment_summary": [dict(row) for row in summary]}


def _year_end_questions() -> list[str]:
    return [
        "Have all director loan movements been reconciled and evidenced?",
        "Have all dividends been backed by board minutes and vouchers?",
        "Are all capital assets identified and depreciation policy agreed?",
        "Are there unresolved review queue items impacting year-end adjustments?",
        "Are corporation tax-sensitive categories reviewed for disallowable items?",
    ]


def build_year_end_pack(db_path: str | Path, output_dir: str | Path) -> dict[str, str]:
    output_root = Path(output_dir).resolve()
    output_root.mkdir(parents=True, exist_ok=True)

    director_loan_path = output_root / "director_loan_register.json"
    dividend_path = output_root / "dividend_register.json"
    fixed_asset_path = output_root / "fixed_asset_schedule.json"
    questions_path = output_root / "year_end_questions.json"
    corp_tax_visibility_path = output_root / "corporation_tax_visibility.json"

    _write_json(director_loan_path, _build_director_loan_register(db_path))
    _write_json(dividend_path, _build_dividend_register(db_path))
    _write_json(fixed_asset_path, _build_fixed_asset_schedule(db_path))
    _write_json(questions_path, {"questions": _year_end_questions()})
    _write_json(corp_tax_visibility_path, _build_corporation_tax_visibility(db_path))

    return {
        "director_loan_register": str(director_loan_path),
        "dividend_register": str(dividend_path),
        "fixed_asset_schedule": str(fixed_asset_path),
        "year_end_questions": str(questions_path),
        "corporation_tax_visibility": str(corp_tax_visibility_path),
    }
