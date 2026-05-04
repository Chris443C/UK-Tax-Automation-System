from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from tests.helpers import load_migrate_module
from uk_accounting.engine.matching.pipeline import (
    list_unmatched_documents,
    list_unmatched_transactions,
    run_matching_pipeline,
)


def setup_db(tmp_path: Path) -> Path:
    db_path = tmp_path / "workspace" / "data" / "app.db"
    migrate_module = load_migrate_module()
    assert migrate_module.run_migrations(db_path=str(db_path)) == 0
    return db_path


def add_transaction(
    db_path: Path,
    *,
    transaction_id: str,
    booking_date: str,
    amount_minor: int,
    reference: str | None = None,
    counterparty_name: str | None = None,
    description: str | None = None,
) -> None:
    amount = f"{amount_minor / 100:.2f}"
    direction = "inflow" if amount_minor > 0 else "outflow" if amount_minor < 0 else "neutral"
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO normalized_transaction (
                transaction_id,
                source_account_id,
                source_account_type,
                booking_date,
                amount,
                amount_minor,
                currency,
                direction,
                counterparty_name,
                reference,
                description,
                status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                transaction_id,
                "bank-main",
                "bank",
                booking_date,
                amount,
                amount_minor,
                "GBP",
                direction,
                counterparty_name,
                reference,
                description,
                "active",
            ),
        )
        conn.commit()


def add_document(
    db_path: Path,
    *,
    document_id: str,
    invoice_date: str | None = None,
    gross_amount: str | None = None,
    net_amount: str | None = None,
    invoice_number: str | None = None,
    supplier_name: str | None = None,
) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO document (
                document_id,
                source_path,
                source_hash,
                source_type,
                original_filename,
                media_type,
                imported_at,
                document_class,
                status
            ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, 'unknown', 'active')
            """,
            (
                document_id,
                f"/synthetic/{document_id}.pdf",
                f"hash-{document_id}",
                "file_import",
                f"{document_id}.pdf",
                "application/pdf",
            ),
        )
        conn.execute(
            """
            INSERT INTO document_extraction (
                extraction_id,
                document_id,
                invoice_number,
                invoice_date,
                supplier_name,
                net_amount,
                gross_amount
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"extract-{document_id}",
                document_id,
                invoice_number,
                invoice_date,
                supplier_name,
                net_amount,
                gross_amount,
            ),
        )
        conn.commit()


def fetch_match_rows(db_path: Path) -> list[dict]:
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT document_id, transaction_id, confidence, status, reason_codes_json
            FROM match_result
            ORDER BY document_id ASC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def test_exact_amount_date_match_and_provenance_retained(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    add_transaction(
        db_path,
        transaction_id="txn-001",
        booking_date="2026-01-10",
        amount_minor=10000,
        reference="INV-100",
        counterparty_name="Acme Ltd",
    )
    add_document(
        db_path,
        document_id="doc-001",
        invoice_date="2026-01-10",
        gross_amount="100.00",
        invoice_number="INV-100",
        supplier_name="Acme Ltd",
    )

    summary = run_matching_pipeline(db_path)
    rows = fetch_match_rows(db_path)

    assert summary["matched"] == 1
    assert rows[0]["status"] == "matched"
    assert rows[0]["transaction_id"] == "txn-001"
    assert rows[0]["document_id"] == "doc-001"


def test_fuzzy_date_window_and_counterparty_reference_match(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    add_transaction(
        db_path,
        transaction_id="txn-002",
        booking_date="2026-01-12",
        amount_minor=10000,
        reference="INV-200",
        counterparty_name="Widget Supplier",
        description="Payment for invoice INV-200",
    )
    add_document(
        db_path,
        document_id="doc-002",
        invoice_date="2026-01-10",
        gross_amount="100.00",
        invoice_number="INV-200",
        supplier_name="Widget Supplier",
    )

    summary = run_matching_pipeline(db_path)
    rows = fetch_match_rows(db_path)
    reasons = json.loads(rows[0]["reason_codes_json"])

    assert summary["matched"] == 1
    assert rows[0]["status"] == "matched"
    assert "date_window" in reasons
    assert "reference_match" in reasons
    assert "counterparty_match" in reasons


def test_duplicate_candidates_result_in_unresolved(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    add_transaction(db_path, transaction_id="txn-003a", booking_date="2026-01-10", amount_minor=5000)
    add_transaction(db_path, transaction_id="txn-003b", booking_date="2026-01-10", amount_minor=5000)
    add_document(
        db_path,
        document_id="doc-003",
        invoice_date="2026-01-10",
        gross_amount="50.00",
    )

    summary = run_matching_pipeline(db_path)
    rows = fetch_match_rows(db_path)
    reasons = json.loads(rows[0]["reason_codes_json"])

    assert summary["unresolved"] == 1
    assert rows[0]["status"] == "unresolved"
    assert "duplicate_candidates" in reasons


def test_low_confidence_remains_unresolved(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    add_transaction(
        db_path,
        transaction_id="txn-004",
        booking_date="2026-01-10",
        amount_minor=1100,
        reference="REF-LOW",
    )
    add_document(
        db_path,
        document_id="doc-004",
        invoice_number="REF-LOW",
    )

    summary = run_matching_pipeline(db_path)
    rows = fetch_match_rows(db_path)
    reasons = json.loads(rows[0]["reason_codes_json"])

    assert summary["unresolved"] == 1
    assert rows[0]["status"] == "unresolved"
    assert "low_confidence" in reasons


def test_unmatched_transaction_and_document_views(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    add_transaction(db_path, transaction_id="txn-005a", booking_date="2026-01-10", amount_minor=7000)
    add_transaction(db_path, transaction_id="txn-005b", booking_date="2026-01-11", amount_minor=8000)
    add_document(
        db_path,
        document_id="doc-005a",
        invoice_date="2026-01-10",
        gross_amount="70.00",
    )
    add_document(
        db_path,
        document_id="doc-005b",
        invoice_date="2026-03-10",
        gross_amount="999.99",
    )

    run_matching_pipeline(db_path)
    unmatched_transactions = list_unmatched_transactions(db_path)
    unmatched_documents = list_unmatched_documents(db_path)

    unmatched_tx_ids = {row["transaction_id"] for row in unmatched_transactions}
    unmatched_doc_ids = {row["document_id"] for row in unmatched_documents}

    assert "txn-005b" in unmatched_tx_ids
    assert "doc-005b" in unmatched_doc_ids
