"""Repository helpers for core write paths.

Recommended save path in your repo:
    src/uk_accounting/storage/repositories.py
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from uk_accounting.storage.sqlite import connection


def insert_raw_transaction(record: dict[str, Any], db_path: str | Path | None = None) -> None:
    with connection(db_path) as conn:
        with conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO raw_transaction (
                    raw_transaction_id,
                    source_system,
                    source_file,
                    source_hash,
                    imported_at,
                    record_index,
                    raw_payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["raw_transaction_id"],
                    record["source_system"],
                    record["source_file"],
                    record.get("source_hash"),
                    record["imported_at"],
                    record.get("record_index"),
                    record["raw_payload_json"],
                ),
            )


def insert_normalized_transaction(record: dict[str, Any], db_path: str | Path | None = None) -> None:
    with connection(db_path) as conn:
        with conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO normalized_transaction (
                    transaction_id,
                    raw_transaction_id,
                    source_account_id,
                    source_account_type,
                    booking_date,
                    value_date,
                    amount,
                    amount_minor,
                    currency,
                    direction,
                    counterparty_name,
                    reference,
                    description,
                    balance_after,
                    balance_after_minor,
                    import_fingerprint,
                    period_key,
                    status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["transaction_id"],
                    record.get("raw_transaction_id"),
                    record["source_account_id"],
                    record.get("source_account_type"),
                    record["booking_date"],
                    record.get("value_date"),
                    record["amount"],
                    record["amount_minor"],
                    record["currency"],
                    record["direction"],
                    record.get("counterparty_name"),
                    record.get("reference"),
                    record.get("description"),
                    record.get("balance_after"),
                    record.get("balance_after_minor"),
                    record.get("import_fingerprint"),
                    record.get("period_key"),
                    record["status"],
                ),
            )


def import_transaction_batch(
    records: list[dict[str, dict[str, Any]]],
    db_path: str | Path | None = None,
) -> dict[str, int]:
    inserted_raw = 0
    inserted_normalized = 0

    with connection(db_path) as conn:
        existing_fingerprints: set[str] = set()
        batch_fingerprints = {
            item["normalized"].get("import_fingerprint")
            for item in records
            if item["normalized"].get("import_fingerprint")
        }
        if batch_fingerprints:
            placeholders = ",".join("?" for _ in batch_fingerprints)
            rows = conn.execute(
                f"""
                SELECT import_fingerprint
                FROM normalized_transaction
                WHERE import_fingerprint IN ({placeholders})
                """,
                list(batch_fingerprints),
            ).fetchall()
            existing_fingerprints = {row[0] for row in rows if row[0]}

        with conn:
            for item in records:
                raw = item["raw"]
                normalized = item["normalized"]

                before = conn.total_changes
                conn.execute(
                    """
                    INSERT OR IGNORE INTO raw_transaction (
                        raw_transaction_id,
                        source_system,
                        source_file,
                        source_hash,
                        imported_at,
                        record_index,
                        raw_payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        raw["raw_transaction_id"],
                        raw["source_system"],
                        raw["source_file"],
                        raw.get("source_hash"),
                        raw["imported_at"],
                        raw.get("record_index"),
                        raw["raw_payload_json"],
                    ),
                )
                if conn.total_changes > before:
                    inserted_raw += 1

                fingerprint = normalized.get("import_fingerprint")
                if fingerprint and fingerprint in existing_fingerprints:
                    continue

                before = conn.total_changes
                conn.execute(
                    """
                    INSERT OR IGNORE INTO normalized_transaction (
                        transaction_id,
                        raw_transaction_id,
                        source_account_id,
                        source_account_type,
                        booking_date,
                        value_date,
                        amount,
                        amount_minor,
                        currency,
                        direction,
                        counterparty_name,
                        reference,
                        description,
                        balance_after,
                        balance_after_minor,
                        import_fingerprint,
                        period_key,
                        status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        normalized["transaction_id"],
                        normalized.get("raw_transaction_id"),
                        normalized["source_account_id"],
                        normalized.get("source_account_type"),
                        normalized["booking_date"],
                        normalized.get("value_date"),
                        normalized["amount"],
                        normalized["amount_minor"],
                        normalized["currency"],
                        normalized["direction"],
                        normalized.get("counterparty_name"),
                        normalized.get("reference"),
                        normalized.get("description"),
                        normalized.get("balance_after"),
                        normalized.get("balance_after_minor"),
                        normalized.get("import_fingerprint"),
                        normalized.get("period_key"),
                        normalized["status"],
                    ),
                )
                if conn.total_changes > before:
                    inserted_normalized += 1
                    if fingerprint:
                        existing_fingerprints.add(fingerprint)

    return {
        "records_received": len(records),
        "raw_inserted": inserted_raw,
        "normalized_inserted": inserted_normalized,
    }


def find_document_by_source_hash(source_hash: str, db_path: str | Path | None = None) -> dict[str, Any] | None:
    with connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT
                document_id,
                source_hash,
                source_path,
                original_filename
            FROM document
            WHERE source_hash = ?
            LIMIT 1
            """,
            (source_hash,),
        ).fetchone()
        return dict(row) if row else None


def insert_document(record: dict[str, Any], db_path: str | Path | None = None) -> None:
    with connection(db_path) as conn:
        with conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO document (
                    document_id,
                    source_path,
                    source_hash,
                    source_type,
                    original_filename,
                    media_type,
                    imported_at,
                    document_class,
                    language,
                    page_count,
                    ocr_required,
                    status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["document_id"],
                    record["source_path"],
                    record["source_hash"],
                    record["source_type"],
                    record.get("original_filename"),
                    record.get("media_type"),
                    record.get("imported_at"),
                    record.get("document_class", "unknown"),
                    record.get("language"),
                    record.get("page_count"),
                    int(bool(record.get("ocr_required", False))),
                    record.get("status", "active"),
                ),
            )


def insert_document_extraction(record: dict[str, Any], db_path: str | Path | None = None) -> None:
    with connection(db_path) as conn:
        with conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO document_extraction (
                    extraction_id,
                    document_id,
                    extractor_version,
                    extracted_at,
                    supplier_name,
                    invoice_number,
                    invoice_date,
                    net_amount,
                    vat_amount,
                    gross_amount,
                    currency,
                    confidence_overall,
                    extracted_text_path,
                    confidence_fields_json,
                    review_required
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["extraction_id"],
                    record["document_id"],
                    record.get("extractor_version"),
                    record.get("extracted_at"),
                    record.get("supplier_name"),
                    record.get("invoice_number"),
                    record.get("invoice_date"),
                    record.get("net_amount"),
                    record.get("vat_amount"),
                    record.get("gross_amount"),
                    record.get("currency"),
                    record.get("confidence_overall"),
                    record.get("extracted_text_path"),
                    record.get("confidence_fields_json"),
                    int(bool(record.get("review_required", False))),
                ),
            )
