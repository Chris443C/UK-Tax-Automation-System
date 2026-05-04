from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from uk_accounting.storage.sqlite import connection


def list_counterparty_rules(db_path: str | Path) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                counterparty_id,
                display_name,
                default_category,
                default_vat_treatment,
                auto_match_enabled,
                notes
            FROM counterparty
            ORDER BY display_name ASC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def upsert_counterparty_rule(
    db_path: str | Path,
    *,
    display_name: str,
    default_category: str,
    default_vat_treatment: str,
    notes: str | None = None,
    auto_match_enabled: bool = True,
) -> str:
    counterparty_id = f"cp_{hashlib.sha256(display_name.lower().encode('utf-8')).hexdigest()[:16]}"
    with connection(db_path) as conn:
        with conn:
            conn.execute(
                """
                INSERT INTO counterparty (
                    counterparty_id,
                    display_name,
                    type,
                    default_category,
                    default_vat_treatment,
                    auto_match_enabled,
                    notes
                ) VALUES (?, ?, 'rule', ?, ?, ?, ?)
                ON CONFLICT(counterparty_id) DO UPDATE SET
                    default_category = excluded.default_category,
                    default_vat_treatment = excluded.default_vat_treatment,
                    auto_match_enabled = excluded.auto_match_enabled,
                    notes = excluded.notes,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    counterparty_id,
                    display_name,
                    default_category,
                    default_vat_treatment,
                    int(auto_match_enabled),
                    notes,
                ),
            )
    return counterparty_id


def delete_counterparty_rule(db_path: str | Path, display_name: str) -> int:
    counterparty_id = f"cp_{hashlib.sha256(display_name.lower().encode('utf-8')).hexdigest()[:16]}"
    with connection(db_path) as conn:
        with conn:
            result = conn.execute("DELETE FROM counterparty WHERE counterparty_id = ?", (counterparty_id,))
    return result.rowcount
