from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from uk_accounting.engine.ingestion.csv_import import CsvMapping


def get_adapter_mapping(adapter_name: str) -> CsvMapping:
    name = adapter_name.strip().lower()

    if name == "lloyds":
        return CsvMapping(
            booking_date="Date",
            currency="Currency",
            amount_in="Money In",
            amount_out="Money Out",
            description="Description",
            reference="Reference",
            counterparty_name="Description",
            balance_after="Balance",
            date_format="%d/%m/%Y|%Y-%m-%d",
            delimiter=",",
        )

    if name == "barclays":
        return CsvMapping(
            booking_date="Date",
            currency="Currency",
            amount_in="Paid In",
            amount_out="Paid Out",
            description="Description",
            reference="Reference",
            counterparty_name="Counterparty",
            balance_after="Balance",
            date_format="%d/%m/%Y|%Y-%m-%d",
            delimiter=",",
        )

    if name == "semicolon_generic":
        return CsvMapping(
            booking_date="booking_date",
            currency="currency",
            amount="amount",
            description="description",
            reference="reference",
            counterparty_name="counterparty_name",
            value_date="value_date",
            balance_after="balance_after",
            date_format="%Y-%m-%d|%d/%m/%Y",
            delimiter=";",
        )

    raise ValueError(f"Unsupported adapter '{adapter_name}'. Supported adapters: lloyds, barclays, semicolon_generic.")


def list_supported_adapters() -> list[str]:
    return ["lloyds", "barclays", "semicolon_generic"]
