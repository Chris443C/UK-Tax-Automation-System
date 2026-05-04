from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from uk_accounting.engine.matching.pipeline import list_unmatched_documents, list_unmatched_transactions
from uk_accounting.engine.query.transactions import list_transactions
from uk_accounting.storage.sqlite import connection


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _serialize_decimal_value(value: Any) -> str:
    if value is None:
        return "0.00"
    return str(value)


def _build_vat_pack(db_path: str | Path) -> dict[str, Any]:
    with connection(db_path) as conn:
        entries = conn.execute(
            """
            SELECT
                vat_entry_id,
                ledger_entry_id,
                vat_period_key,
                vat_treatment,
                net_amount,
                vat_amount,
                gross_amount,
                review_required
            FROM vat_entry
            ORDER BY vat_entry_id ASC
            """
        ).fetchall()
        summary = conn.execute(
            """
            SELECT
                vat_treatment,
                COUNT(*) AS entry_count,
                COALESCE(SUM(CAST(net_amount AS NUMERIC)), 0) AS total_net,
                COALESCE(SUM(CAST(vat_amount AS NUMERIC)), 0) AS total_vat,
                COALESCE(SUM(CAST(gross_amount AS NUMERIC)), 0) AS total_gross
            FROM vat_entry
            GROUP BY vat_treatment
            ORDER BY vat_treatment ASC
            """
        ).fetchall()

    return {
        "summary": [dict(item) for item in summary],
        "entries": [dict(item) for item in entries],
    }


def _build_financial_overview(db_path: str | Path) -> dict[str, Any]:
    with connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS transaction_count,
                COALESCE(SUM(amount_minor), 0) AS net_minor_total
            FROM normalized_transaction
            WHERE status = 'active'
            """
        ).fetchone()
        unresolved_matches = conn.execute(
            """
            SELECT COUNT(*) AS unresolved_count
            FROM match_result
            WHERE status IN ('suggested', 'unresolved')
            """
        ).fetchone()

    return {
        "transaction_count": row["transaction_count"],
        "net_minor_total": row["net_minor_total"],
        "unresolved_match_count": unresolved_matches["unresolved_count"],
    }


def _build_unresolved_report(db_path: str | Path) -> dict[str, Any]:
    unmatched_transactions = list_unmatched_transactions(db_path)
    unmatched_documents = list_unmatched_documents(db_path)

    with connection(db_path) as conn:
        review_rows = conn.execute(
            """
            SELECT
                ledger_entry_id,
                transaction_id,
                category,
                vat_treatment,
                review_status
            FROM ledger_entry
            WHERE review_status = 'required'
            ORDER BY ledger_entry_id ASC
            """
        ).fetchall()
        unresolved_matches = conn.execute(
            """
            SELECT
                match_id,
                transaction_id,
                document_id,
                confidence,
                status,
                reason_codes_json
            FROM match_result
            WHERE status IN ('suggested', 'unresolved')
            ORDER BY match_id ASC
            """
        ).fetchall()

    return {
        "unmatched_transactions": unmatched_transactions,
        "unmatched_documents": unmatched_documents,
        "review_required_ledger_entries": [dict(row) for row in review_rows],
        "unresolved_matches": [dict(row) for row in unresolved_matches],
    }


def _build_accountant_pack(db_path: str | Path) -> dict[str, Any]:
    with connection(db_path) as conn:
        transaction_count = conn.execute(
            "SELECT COUNT(*) AS count FROM normalized_transaction WHERE status = 'active'"
        ).fetchone()["count"]
        document_count = conn.execute(
            "SELECT COUNT(*) AS count FROM document WHERE status = 'active'"
        ).fetchone()["count"]
        matched_count = conn.execute(
            "SELECT COUNT(*) AS count FROM match_result WHERE status = 'matched'"
        ).fetchone()["count"]
        unresolved_count = conn.execute(
            "SELECT COUNT(*) AS count FROM match_result WHERE status IN ('suggested', 'unresolved')"
        ).fetchone()["count"]

    return {
        "counts": {
            "transactions": transaction_count,
            "documents": document_count,
            "matched": matched_count,
            "unresolved": unresolved_count,
        },
        "financial_overview": _build_financial_overview(db_path),
        "vat_pack_summary": _build_vat_pack(db_path)["summary"],
    }


def _write_transactions_csv(db_path: str | Path, output_path: Path) -> None:
    rows = list_transactions(db_path=db_path, limit=1000000)
    fieldnames = [
        "transaction_id",
        "booking_date",
        "amount",
        "currency",
        "direction",
        "counterparty_name",
        "reference",
        "description",
        "period_key",
        "status",
    ]
    with output_path.open("w", encoding="utf-8", newline="") as file_handle:
        writer = csv.DictWriter(file_handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field) for field in fieldnames})


def build_exports(db_path: str | Path, output_dir: str | Path) -> dict[str, str]:
    output_root = Path(output_dir).resolve()
    output_root.mkdir(parents=True, exist_ok=True)

    transactions_csv_path = output_root / "transactions_export.csv"
    vat_pack_path = output_root / "vat_pack.json"
    accountant_pack_path = output_root / "accountant_pack.json"
    financial_overview_path = output_root / "financial_overview.json"
    unresolved_report_path = output_root / "unresolved_items.json"

    _write_transactions_csv(db_path, transactions_csv_path)
    _write_json(vat_pack_path, _build_vat_pack(db_path))
    _write_json(accountant_pack_path, _build_accountant_pack(db_path))
    _write_json(financial_overview_path, _build_financial_overview(db_path))
    _write_json(unresolved_report_path, _build_unresolved_report(db_path))

    return {
        "transactions_csv": str(transactions_csv_path),
        "vat_pack": str(vat_pack_path),
        "accountant_pack": str(accountant_pack_path),
        "financial_overview": str(financial_overview_path),
        "unresolved_items": str(unresolved_report_path),
    }
