from __future__ import annotations

import csv
import json
from pathlib import Path

from tests.test_matching_pipeline import add_document, add_transaction, setup_db
from uk_accounting.engine.categorisation.vat import run_categorisation_and_vat
from uk_accounting.engine.exports.reports import build_exports
from uk_accounting.engine.matching.pipeline import run_matching_pipeline


def test_export_pack_generation_and_contents(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    add_transaction(
        db_path,
        transaction_id="txn-exp-1",
        booking_date="2026-01-10",
        amount_minor=10000,
        counterparty_name="Client Ltd",
        reference="INV-EXP-1",
        description="Invoice settlement INV-EXP-1",
    )
    add_transaction(
        db_path,
        transaction_id="txn-exp-2",
        booking_date="2026-01-11",
        amount_minor=-12000,
        counterparty_name="Amazon UK",
        description="Office supplies",
    )
    add_document(
        db_path,
        document_id="doc-exp-1",
        invoice_date="2026-01-10",
        gross_amount="100.00",
        invoice_number="INV-EXP-1",
        supplier_name="Client Ltd",
    )
    add_document(
        db_path,
        document_id="doc-exp-2",
        invoice_date="2026-03-10",
        gross_amount="999.99",
    )

    run_matching_pipeline(db_path)
    run_categorisation_and_vat(db_path)

    output_dir = tmp_path / "custom-exports"
    outputs = build_exports(db_path, output_dir)

    assert Path(outputs["transactions_csv"]).exists()
    assert Path(outputs["vat_pack"]).exists()
    assert Path(outputs["accountant_pack"]).exists()
    assert Path(outputs["financial_overview"]).exists()
    assert Path(outputs["unresolved_items"]).exists()

    with Path(outputs["transactions_csv"]).open("r", encoding="utf-8", newline="") as file_handle:
        reader = csv.DictReader(file_handle)
        rows = list(reader)
    assert len(rows) == 2
    assert {row["amount"] for row in rows} == {"100.00", "-120.00"}

    vat_pack = json.loads(Path(outputs["vat_pack"]).read_text(encoding="utf-8"))
    assert "summary" in vat_pack
    assert "entries" in vat_pack

    accountant_pack = json.loads(Path(outputs["accountant_pack"]).read_text(encoding="utf-8"))
    assert accountant_pack["counts"]["transactions"] == 2

    financial_overview = json.loads(Path(outputs["financial_overview"]).read_text(encoding="utf-8"))
    assert financial_overview["transaction_count"] == 2

    unresolved = json.loads(Path(outputs["unresolved_items"]).read_text(encoding="utf-8"))
    assert unresolved["unmatched_documents"]

    gitignore = Path(".gitignore").read_text(encoding="utf-8")
    assert "05-deliverables/exports/" in gitignore
