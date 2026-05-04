"""CSV bank transaction importer.

Recommended save path in your repo:
    src/uk_accounting/engine/ingestion/csv_import.py

Current scope:
- generic CSV importer with explicit column mapping
- inserts into raw_transaction and normalized_transaction
- deterministic IDs and import fingerprints
- no bank-specific auto-detection yet
"""

from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

PENCE = Decimal("0.01")


@dataclass(slots=True)
class CsvMapping:
    booking_date: str
    currency: str
    amount: str | None = None
    amount_in: str | None = None
    amount_out: str | None = None
    description: str | None = None
    reference: str | None = None
    counterparty_name: str | None = None
    value_date: str | None = None
    balance_after: str | None = None
    source_account_id: str = "default_account"
    source_account_type: str = "bank"
    date_format: str = "%Y-%m-%d"
    delimiter: str | None = None


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def make_raw_transaction_id(source_file: str, record_index: int, row_json: str) -> str:
    seed = f"{source_file}|{record_index}|{row_json}"
    return f"raw_txn_{sha256_text(seed)[:16]}"


def make_transaction_id(raw_transaction_id: str) -> str:
    return f"txn_{sha256_text(raw_transaction_id)[:16]}"


def make_import_fingerprint(
    booking_date: str,
    amount: Decimal,
    currency: str,
    description: str,
    reference: str,
) -> str:
    seed = f"{booking_date}|{format(amount, 'f')}|{currency}|{description}|{reference}"
    return sha256_text(seed)


def parse_date(value: str, date_format: str) -> str:
    formats = [fmt.strip() for fmt in date_format.split("|") if fmt.strip()]
    for fmt in formats:
        try:
            return datetime.strptime(value.strip(), fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError(f"Unable to parse date '{value}' with formats: {', '.join(formats)}")


def parse_amount(value: str) -> Decimal:
    cleaned = value.strip().replace(",", "").replace(" ", "")
    for symbol in ("£", "$", "€"):
        cleaned = cleaned.replace(symbol, "")
    if cleaned.upper().startswith("GBP"):
        cleaned = cleaned[3:]
    if cleaned.upper().endswith("GBP"):
        cleaned = cleaned[:-3]
    if cleaned.startswith("(") and cleaned.endswith(")"):
        cleaned = "-" + cleaned[1:-1]
    try:
        return Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid monetary value: {value!r}") from exc


def decimal_to_minor_units(amount: Decimal) -> int:
    quantized = amount.quantize(PENCE)
    if quantized != amount:
        raise ValueError(f"Amount has more than 2 decimal places: {amount}")
    return int((quantized * 100).to_integral_exact())


def derive_direction(amount: Decimal) -> str:
    if amount > 0:
        return "inflow"
    if amount < 0:
        return "outflow"
    return "neutral"


def derive_period_key(booking_date_iso: str) -> str:
    dt = datetime.strptime(booking_date_iso, "%Y-%m-%d")
    quarter = ((dt.month - 1) // 3) + 1
    return f"{dt.year}-Q{quarter}"


def import_csv_transactions(
    csv_path: str | Path,
    mapping: CsvMapping,
) -> list[dict[str, Any]]:
    path = Path(csv_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")

    source_hash = sha256_file(path)
    imported_at = datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    records: list[dict[str, Any]] = []

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        if mapping.delimiter:
            reader = csv.DictReader(f, delimiter=mapping.delimiter)
        else:
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;|\t")
                reader = csv.DictReader(f, dialect=dialect)
            except csv.Error:
                reader = csv.DictReader(f)

        seen_fingerprints: set[str] = set()
        for idx, row in enumerate(reader, start=1):
            row_json = json.dumps(row, sort_keys=True, ensure_ascii=False)
            raw_transaction_id = make_raw_transaction_id(str(path), idx, row_json)
            transaction_id = make_transaction_id(raw_transaction_id)

            booking_date = parse_date(row[mapping.booking_date], mapping.date_format)
            value_date = (
                parse_date(row[mapping.value_date], mapping.date_format)
                if mapping.value_date and row.get(mapping.value_date)
                else None
            )
            if mapping.amount:
                amount = parse_amount(row[mapping.amount])
            else:
                inflow = parse_amount(row.get(mapping.amount_in, "0") or "0") if mapping.amount_in else Decimal("0")
                outflow = parse_amount(row.get(mapping.amount_out, "0") or "0") if mapping.amount_out else Decimal("0")
                amount = inflow - outflow
            currency = row[mapping.currency].strip()
            description = row.get(mapping.description, "").strip() if mapping.description else ""
            reference = row.get(mapping.reference, "").strip() if mapping.reference else ""
            counterparty_name = (
                row.get(mapping.counterparty_name, "").strip()
                if mapping.counterparty_name
                else ""
            )

            balance_after = None
            if mapping.balance_after and row.get(mapping.balance_after):
                balance_after = parse_amount(row[mapping.balance_after])

            direction = derive_direction(amount)
            period_key = derive_period_key(booking_date)
            import_fingerprint = make_import_fingerprint(
                booking_date=booking_date,
                amount=amount,
                currency=currency,
                description=description,
                reference=reference,
            )
            if import_fingerprint in seen_fingerprints:
                continue
            seen_fingerprints.add(import_fingerprint)

            raw_record = {
                "raw_transaction_id": raw_transaction_id,
                "source_system": "csv_import",
                "source_file": str(path),
                "source_hash": source_hash,
                "imported_at": imported_at,
                "record_index": idx,
                "raw_payload_json": row_json,
            }

            normalized_record = {
                "transaction_id": transaction_id,
                "raw_transaction_id": raw_transaction_id,
                "source_account_id": mapping.source_account_id,
                "source_account_type": mapping.source_account_type,
                "booking_date": booking_date,
                "value_date": value_date,
                "amount": format(amount, "f"),
                "amount_minor": decimal_to_minor_units(amount),
                "currency": currency,
                "direction": direction,
                "counterparty_name": counterparty_name or None,
                "reference": reference or None,
                "description": description or None,
                "balance_after": format(balance_after, "f") if balance_after is not None else None,
                "balance_after_minor": (
                    decimal_to_minor_units(balance_after)
                    if balance_after is not None
                    else None
                ),
                "import_fingerprint": import_fingerprint,
                "period_key": period_key,
                "status": "active",
            }

            records.append(
                {
                    "raw": raw_record,
                    "normalized": normalized_record,
                }
            )

    return records
