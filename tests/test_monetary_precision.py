from __future__ import annotations

import sqlite3
from decimal import Decimal
from pathlib import Path

import pytest

from tests.helpers import load_migrate_module
from uk_accounting.engine.ingestion.csv_import import (
    CsvMapping,
    decimal_to_minor_units,
    import_csv_transactions,
    parse_amount,
)
from uk_accounting.engine.query.transactions import list_transactions
from uk_accounting.storage.repositories import import_transaction_batch


def test_parse_amount_handles_currency_formats() -> None:
    assert parse_amount("1234.56") == Decimal("1234.56")
    assert parse_amount("1,234.56") == Decimal("1234.56")
    assert parse_amount("£1,234.56") == Decimal("1234.56")
    assert parse_amount("(250.75)") == Decimal("-250.75")
    assert parse_amount("GBP100.00") == Decimal("100.00")


def test_decimal_to_minor_units_rejects_excess_precision() -> None:
    assert decimal_to_minor_units(Decimal("10.25")) == 1025
    with pytest.raises(ValueError):
        decimal_to_minor_units(Decimal("10.255"))


def test_import_and_query_preserve_exact_monetary_values(tmp_path: Path) -> None:
    csv_path = tmp_path / "money.csv"
    csv_path.write_text(
        (
            "booking_date,amount,currency,description,reference,counterparty_name,value_date,balance_after\n"
            "2026-01-01,0.10,GBP,Small credit,R1,Counterparty A,2026-01-01,1000.10\n"
            "2026-01-02,-0.20,GBP,Small debit,R2,Counterparty B,2026-01-02,999.90\n"
        ),
        encoding="utf-8",
    )

    mapping = CsvMapping(
        booking_date="booking_date",
        amount="amount",
        currency="currency",
        description="description",
        reference="reference",
        counterparty_name="counterparty_name",
        value_date="value_date",
        balance_after="balance_after",
    )

    records = import_csv_transactions(csv_path, mapping)
    assert records[0]["normalized"]["amount"] == "0.10"
    assert records[1]["normalized"]["amount"] == "-0.20"
    assert records[0]["normalized"]["amount_minor"] == 10
    assert records[1]["normalized"]["amount_minor"] == -20

    db_path = tmp_path / "workspace" / "data" / "app.db"
    migrate_module = load_migrate_module()
    assert migrate_module.run_migrations(db_path=str(db_path)) == 0

    result = import_transaction_batch(records, db_path=db_path)
    assert result["normalized_inserted"] == 2

    rows = list_transactions(db_path=db_path, limit=10)
    assert rows[0]["amount"] == "0.10"
    assert rows[1]["amount"] == "-0.20"
    assert rows[0]["balance_after"] == "1000.10"
    assert rows[1]["balance_after"] == "999.90"

    with sqlite3.connect(db_path) as conn:
        stored = conn.execute(
            "SELECT amount_minor, balance_after_minor FROM normalized_transaction ORDER BY booking_date ASC"
        ).fetchall()
    assert stored == [(10, 100010), (-20, 99990)]
