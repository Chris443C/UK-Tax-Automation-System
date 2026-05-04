from __future__ import annotations

import json
import sqlite3
from argparse import Namespace
from pathlib import Path

from tests.helpers import load_migrate_module
from uk_accounting.cli.main import command_intake_documents
from uk_accounting.engine.documents.intake import discover_document_files, ingest_documents, sha256_file


def setup_workspace_db(tmp_path: Path) -> tuple[Path, Path]:
    workspace = tmp_path / "workspace"
    db_path = workspace / "data" / "app.db"
    workspace.mkdir(parents=True, exist_ok=True)
    migrate_module = load_migrate_module()
    assert migrate_module.run_migrations(db_path=str(db_path)) == 0
    return workspace, db_path


def test_document_intake_scan_and_registration_with_duplicates(tmp_path: Path) -> None:
    workspace, db_path = setup_workspace_db(tmp_path)
    intake_dir = workspace / "01-intake"
    intake_dir.mkdir(parents=True, exist_ok=True)

    pdf_path = intake_dir / "invoice-001.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 synthetic fixture")
    image_path = intake_dir / "receipt-001.png"
    image_path.write_bytes(b"png fixture data")
    unsupported_path = intake_dir / "notes.txt"
    unsupported_path.write_text("not a supported type", encoding="utf-8")

    result = ingest_documents(
        intake_dir,
        workspace,
        db_path,
        pdf_text_extractor=lambda _path: "PDF extracted text",
        ocr_extractor=lambda _path: "OCR extracted text",
    )

    assert result == {
        "scanned": 3,
        "registered": 2,
        "duplicates": 0,
        "unsupported": 1,
        "errors": 0,
    }

    with sqlite3.connect(db_path) as conn:
        documents = conn.execute(
            "SELECT source_hash, original_filename FROM document ORDER BY original_filename"
        ).fetchall()
    assert len(documents) == 2
    assert all(row[0] for row in documents)

    second_result = ingest_documents(
        intake_dir,
        workspace,
        db_path,
        pdf_text_extractor=lambda _path: "PDF extracted text",
        ocr_extractor=lambda _path: "OCR extracted text",
    )
    assert second_result["duplicates"] == 2
    assert second_result["registered"] == 0


def test_document_hash_generation_is_stable(tmp_path: Path) -> None:
    source_file = tmp_path / "receipt.pdf"
    source_file.write_bytes(b"same-content")
    assert sha256_file(source_file) == sha256_file(source_file)


def test_pdf_and_ocr_hooks_can_be_mocked_and_store_extracted_text(tmp_path: Path) -> None:
    workspace, db_path = setup_workspace_db(tmp_path)
    intake_dir = workspace / "01-intake"
    intake_dir.mkdir(parents=True, exist_ok=True)

    pdf_path = intake_dir / "scan.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 synthetic")
    image_path = intake_dir / "receipt.jpg"
    image_path.write_bytes(b"fake-image")

    result = ingest_documents(
        intake_dir,
        workspace,
        db_path,
        pdf_text_extractor=lambda _path: "PDF TEXT",
        ocr_extractor=lambda _path: "OCR TEXT",
    )
    assert result["registered"] == 2

    with sqlite3.connect(db_path) as conn:
        extraction_paths = conn.execute(
            "SELECT extracted_text_path FROM document_extraction ORDER BY extraction_id"
        ).fetchall()

    assert len(extraction_paths) == 2
    for (text_path,) in extraction_paths:
        extracted_file = Path(text_path)
        assert extracted_file.exists()
        assert extracted_file.read_text(encoding="utf-8") in {"PDF TEXT", "OCR TEXT"}


def test_missing_or_unsupported_input_handling(tmp_path: Path) -> None:
    missing_dir = tmp_path / "missing-intake"
    assert discover_document_files(missing_dir) == []

    workspace, db_path = setup_workspace_db(tmp_path)
    result = ingest_documents(missing_dir, workspace, db_path)
    assert result == {
        "scanned": 0,
        "registered": 0,
        "duplicates": 0,
        "unsupported": 0,
        "errors": 0,
    }


def test_errors_do_not_leak_raw_extracted_text_in_results(tmp_path: Path) -> None:
    workspace, db_path = setup_workspace_db(tmp_path)
    intake_dir = workspace / "01-intake"
    intake_dir.mkdir(parents=True, exist_ok=True)

    image_path = intake_dir / "receipt.png"
    image_path.write_bytes(b"fake-image")
    secret_snippet = "SECRET_DOCUMENT_TEXT_123"

    def failing_ocr(_path: Path) -> str:
        raise RuntimeError(secret_snippet)

    result = ingest_documents(intake_dir, workspace, db_path, ocr_extractor=failing_ocr)
    assert result["errors"] == 1
    assert secret_snippet not in str(result)


def test_cli_document_intake_command(monkeypatch, tmp_path: Path, capsys) -> None:
    workspace, db_path = setup_workspace_db(tmp_path)
    capsys.readouterr()
    intake_dir = workspace / "01-intake"
    intake_dir.mkdir(parents=True, exist_ok=True)
    (intake_dir / "invoice.pdf").write_bytes(b"%PDF synthetic")

    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))

    result_code = command_intake_documents(Namespace(intake_dir=str(intake_dir)))
    assert result_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["registered"] == 1
