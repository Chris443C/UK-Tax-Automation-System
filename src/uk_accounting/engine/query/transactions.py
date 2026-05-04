"""Transaction query helpers.

Recommended save path in your repo:
    src/uk_accounting/engine/query/transactions.py
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

from uk_accounting.storage.sqlite import fetch_all

MINOR_UNITS_DIVISOR = Decimal("100")


def _minor_to_decimal_string(minor: int | None) -> str | None:
    if minor is None:
        return None
    value = Decimal(minor) / MINOR_UNITS_DIVISOR
    return format(value.quantize(Decimal("0.01")), "f")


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
            amount_minor,
            currency,
            direction,
            counterparty_name,
            reference,
            description,
            balance_after,
            balance_after_minor,
            period_key,
            status
        FROM normalized_transaction
        {where_sql}
        ORDER BY booking_date ASC, transaction_id ASC
        LIMIT ?
    """

    rows = fetch_all(query, params, db_path=db_path)
    for row in rows:
        row["amount"] = _minor_to_decimal_string(row.get("amount_minor")) or row.get("amount")
        row["balance_after"] = _minor_to_decimal_string(row.get("balance_after_minor")) or row.get("balance_after")
    return rows
