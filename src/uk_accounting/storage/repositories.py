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

    return {
        "records_received": len(records),
        "raw_inserted": inserted_raw,
        "normalized_inserted": inserted_normalized,
    }
