from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation


@dataclass(slots=True)
class ExtractedFields:
    document_class: str
    supplier_name: str | None
    invoice_number: str | None
    invoice_date: str | None
    net_amount: str | None
    vat_amount: str | None
    gross_amount: str | None
    currency: str | None
    confidence_overall: float
    confidence_fields_json: str


DATE_PATTERNS = ["%Y-%m-%d", "%d/%m/%Y"]


def _normalize_date(value: str | None) -> str | None:
    if not value:
        return None
    raw = value.strip()
    for fmt in DATE_PATTERNS:
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _normalize_amount(value: str | None) -> str | None:
    if not value:
        return None
    cleaned = value.strip().replace(",", "").replace("£", "").replace(" ", "")
    try:
        amount = Decimal(cleaned)
    except InvalidOperation:
        return None
    return format(amount.quantize(Decimal("0.01")), "f")


def _confidence_payload(fields: dict[str, str | None]) -> tuple[float, str]:
    expected = len(fields)
    found = sum(1 for value in fields.values() if value)
    confidence = round(found / expected, 2) if expected else 0.0
    payload = {name: (1.0 if value else 0.0) for name, value in fields.items()}
    return confidence, json.dumps(payload, sort_keys=True)


def extract_document_fields(text: str, original_filename: str) -> ExtractedFields:
    normalized = text or ""
    lower_name = original_filename.lower()

    invoice_number_match = re.search(r"(?i)invoice(?:\s+number|\s+no\.?|)\s*[:#]?\s*([A-Z0-9-]+)", normalized)
    invoice_date_match = re.search(r"(?i)(?:invoice\s+date|date)\s*[:#]?\s*([0-9]{2}/[0-9]{2}/[0-9]{4}|[0-9]{4}-[0-9]{2}-[0-9]{2})", normalized)
    supplier_match = re.search(r"(?i)(?:supplier|merchant|from)\s*[:#]?\s*([^\n\r]+)", normalized)
    net_match = re.search(r"(?i)net\s*(?:amount)?\s*[:#]?\s*([0-9][0-9,]*\.?[0-9]{0,2})", normalized)
    vat_match = re.search(r"(?i)vat\s*(?:amount)?\s*[:#]?\s*([0-9][0-9,]*\.?[0-9]{0,2})", normalized)
    gross_match = re.search(r"(?i)(?:total|gross|amount)\s*[:#]?\s*([0-9][0-9,]*\.?[0-9]{0,2})", normalized)
    currency_match = re.search(r"(?i)\b(GBP|EUR|USD)\b", normalized)
    if currency_match is None and "£" in normalized:
        currency = "GBP"
    else:
        currency = currency_match.group(1).upper() if currency_match else None

    document_class = "purchase_invoice"
    if "receipt" in lower_name or re.search(r"(?i)\breceipt\b", normalized):
        document_class = "receipt"

    supplier_name = supplier_match.group(1).strip() if supplier_match else None
    invoice_number = invoice_number_match.group(1).strip() if invoice_number_match else None
    invoice_date = _normalize_date(invoice_date_match.group(1) if invoice_date_match else None)
    net_amount = _normalize_amount(net_match.group(1) if net_match else None)
    vat_amount = _normalize_amount(vat_match.group(1) if vat_match else None)
    gross_amount = _normalize_amount(gross_match.group(1) if gross_match else None)

    tracked_fields = {
        "supplier_name": supplier_name,
        "invoice_number": invoice_number,
        "invoice_date": invoice_date,
        "net_amount": net_amount,
        "vat_amount": vat_amount,
        "gross_amount": gross_amount,
        "currency": currency,
    }
    confidence_overall, confidence_fields_json = _confidence_payload(tracked_fields)

    return ExtractedFields(
        document_class=document_class,
        supplier_name=supplier_name,
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        net_amount=net_amount,
        vat_amount=vat_amount,
        gross_amount=gross_amount,
        currency=currency,
        confidence_overall=confidence_overall,
        confidence_fields_json=confidence_fields_json,
    )
