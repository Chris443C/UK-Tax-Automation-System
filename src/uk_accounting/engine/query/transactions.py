"""Transaction query helpers.

Recommended save path in your repo:
    src/uk_accounting/engine/query/transactions.py
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from uk_accounting.storage.sqlite import fetch_all


def list_transactions(
    db_path: str | Path | None = None,
    *,
    limit: int = 50,
    period: str | None = None,
    direction: str | None = None,
) -> list[dict[str, Any]]:
    """Return normalized transactions with optional filters."""
    where_clauses: list[str] = []
    params: list[Any] = []

    if period:
        where_clauses.append("period_key = ?")
        params.append(period)

    if direction:
        where_clauses.append("direction = ?")
        params.append(direction)

    where_sql = ""
    if where_clauses:
        where_sql = "WHERE " + " AND ".join(where_clauses)

    params.append(limit)

    query = f"""
        SELECT
            transaction_id,
            booking_date,
            amount,
            currency,
            direction,
            counterparty_name,
            reference,
            description,
            period_key,
            status
        FROM normalized_transaction
        {where_sql}
        ORDER BY booking_date ASC, transaction_id ASC
        LIMIT ?
    """

    return fetch_all(query, params, db_path=db_path)
