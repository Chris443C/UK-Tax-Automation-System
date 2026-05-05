from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Protocol

from uk_accounting.engine.ingestion.csv_import import (
    decimal_to_minor_units,
    derive_direction,
    derive_period_key,
    make_import_fingerprint,
    make_transaction_id,
    parse_amount,
    sha256_text,
)
from uk_accounting.storage.repositories import import_transaction_batch


def mock_open_banking_payload() -> list[dict[str, Any]]:
    return [
        {
            "externalId": "ob-sandbox-001",
            "bookingDate": "2026-04-01",
            "amount": "-50.25",
            "currency": "GBP",
            "description": "Amazon purchase",
            "counterpartyName": "Amazon",
            "reference": "AMZ123",
        },
        {
            "externalId": "ob-sandbox-002",
            "bookingDate": "2026-04-02",
            "amount": "1200.00",
            "currency": "GBP",
            "description": "Client payment",
            "counterpartyName": "Client Ltd",
            "reference": "INV001",
        },
    ]


@dataclass(slots=True)
class OpenBankingHandshakeRequest:
    provider: str = "open_banking_sandbox"


class OpenBankingSandboxConnector(Protocol):
    def handshake_status(self, request: OpenBankingHandshakeRequest) -> dict[str, Any]:
        """Return sandbox handshake/status payload."""

    def fetch_transactions(self) -> list[dict[str, Any]]:
        """Return sandbox-style raw transaction payloads."""


class StaticOpenBankingSandboxConnector:
    """Offline-safe connector abstraction for sandbox integration behavior."""

    def __init__(self, payload: list[dict[str, Any]] | None = None) -> None:
        self._payload = payload or mock_open_banking_payload()
        self.last_handshake_request: OpenBankingHandshakeRequest | None = None

    def handshake_status(self, request: OpenBankingHandshakeRequest) -> dict[str, Any]:
        self.last_handshake_request = request
        return {
            "provider": request.provider,
            "status": "connected",
            "handshake": "sandbox_adapter_ok",
            "transaction_fixture_count": len(self._payload),
        }

    def fetch_transactions(self) -> list[dict[str, Any]]:
        return list(self._payload)


def map_sandbox_transaction_to_import_record(
    payload: dict[str, Any],
    *,
    imported_at: str,
    source_account_id: str,
    source_account_type: str,
) -> dict[str, dict[str, Any]]:
    booking_date = str(payload["bookingDate"]).strip()
    amount = parse_amount(str(payload["amount"]))
    currency = str(payload["currency"]).strip()
    description = str(payload.get("description") or "").strip()
    reference = str(payload.get("reference") or "").strip()
    counterparty_name = str(payload.get("counterpartyName") or "").strip()
    external_id = str(payload.get("externalId") or "").strip()

    canonical_payload_json = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    raw_transaction_id = f"raw_ob_{sha256_text(canonical_payload_json)[:16]}"
    transaction_id = make_transaction_id(raw_transaction_id)
    direction = derive_direction(amount)
    period_key = derive_period_key(booking_date)
    import_fingerprint = make_import_fingerprint(
        booking_date=booking_date,
        amount=amount,
        currency=currency,
        description=description,
        reference=reference or external_id,
    )

    raw = {
        "raw_transaction_id": raw_transaction_id,
        "source_system": "open_banking_sandbox",
        "source_file": "open_banking_sandbox_feed",
        "source_hash": sha256_text(canonical_payload_json),
        "imported_at": imported_at,
        "record_index": None,
        "raw_payload_json": canonical_payload_json,
    }
    normalized = {
        "transaction_id": transaction_id,
        "raw_transaction_id": raw_transaction_id,
        "source_account_id": source_account_id,
        "source_account_type": source_account_type,
        "booking_date": booking_date,
        "value_date": None,
        "amount": format(amount, "f"),
        "amount_minor": decimal_to_minor_units(amount),
        "currency": currency,
        "direction": direction,
        "counterparty_name": counterparty_name or None,
        "reference": (reference or external_id) or None,
        "description": description or None,
        "balance_after": None,
        "balance_after_minor": None,
        "import_fingerprint": import_fingerprint,
        "period_key": period_key,
        "status": "active",
    }
    return {"raw": raw, "normalized": normalized}


def import_sandbox_transactions(
    db_path: str | Path,
    *,
    connector: OpenBankingSandboxConnector | None = None,
    source_account_id: str = "open_banking_sandbox",
    source_account_type: str = "bank_feed",
) -> dict[str, int]:
    active_connector = connector or StaticOpenBankingSandboxConnector()
    payloads = active_connector.fetch_transactions()
    imported_at = datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    records = [
        map_sandbox_transaction_to_import_record(
            payload,
            imported_at=imported_at,
            source_account_id=source_account_id,
            source_account_type=source_account_type,
        )
        for payload in payloads
    ]
    return import_transaction_batch(records, db_path=db_path)
