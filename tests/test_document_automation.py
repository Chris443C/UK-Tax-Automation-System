from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from tests.test_document_intake import setup_workspace_db
from uk_accounting.engine.documents.automation import extract_document_fields
from uk_accounting.engine.documents.intake import ingest_documents


def test_invoice_field_extraction() -> None:
    text = (
        "Supplier: Example Supplies Ltd\n"
        "Invoice Number: INV-12345\n"
        "Invoice Date: 2026-01-20\n"
        "Net: 100.00\n"
        "VAT: 20.00\n"
        "Total: 120.00\n"
        "Currency: GBP\n"
    )
    extracted = extract_document_fields(text, "invoice.pdf")
    assert extracted.supplier_name == "Example Supplies Ltd"
    assert extracted.invoice_number == "INV-12345"
    assert extracted.invoice_date == "2026-01-20"
    assert extracted.net_amount == "100.00"
    assert extracted.vat_amount == "20.00"
    assert extracted.gross_amount == "120.00"
    assert extracted.currency == "GBP"
    assert extracted.confidence_overall > 0.8


def test_receipt_parsing_and_confidence() -> None:
    text = (
        "Receipt\n"
        "Merchant: Coffee Shop\n"
        "Date: 20/01/2026\n"
        "Amount: 12.50\n"
    )
    extracted = extract_document_fields(text, "receipt.jpg")
    assert extracted.document_class == "receipt"
    assert extracted.supplier_name == "Coffee Shop"
    assert extracted.invoice_date == "2026-01-20"
    assert extracted.gross_amount == "12.50"
    confidence_map = json.loads(extracted.confidence_fields_json)
    assert confidence_map["supplier_name"] == 1.0
    assert 0.4 <= extracted.confidence_overall <= 1.0


def test_document_intake_stores_extracted_fields_and_confidence(tmp_path: Path) -> None:
    workspace, db_path = setup_workspace_db(tmp_path)
    intake_dir = workspace / "01-intake"
    intake_dir.mkdir(parents=True, exist_ok=True)
    (intake_dir / "invoice-automation.pdf").write_bytes(b"%PDF synthetic")

    invoice_text = (
        "Supplier: Automation Vendor\n"
        "Invoice Number: AUTO-99\n"
        "Invoice Date: 2026-02-01\n"
        "Net: 50.00\n"
        "VAT: 10.00\n"
        "Total: 60.00\n"
        "Currency: GBP\n"
    )
    result = ingest_documents(
        intake_dir,
        workspace,
        db_path,
        pdf_text_extractor=lambda _path: invoice_text,
    )
    assert result["registered"] == 1

    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            """
            SELECT supplier_name, invoice_number, invoice_date, net_amount, vat_amount, gross_amount, currency, confidence_overall
            FROM document_extraction
            LIMIT 1
            """
        ).fetchone()
    assert row == ("Automation Vendor", "AUTO-99", "2026-02-01", 50, 10, 60, "GBP", 1.0)
