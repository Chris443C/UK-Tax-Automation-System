from __future__ import annotations

import hashlib
import mimetypes
from datetime import UTC, datetime
from pathlib import Path
from typing import Callable

from uk_accounting.engine.documents.automation import extract_document_fields
from uk_accounting.storage.repositories import (
    find_document_by_source_hash,
    insert_document,
    insert_document_extraction,
)
from uk_accounting.storage.sqlite import connection

SUPPORTED_DOCUMENT_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff"}
OCR_DOCUMENT_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff"}


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file_handle:
        for chunk in iter(lambda: file_handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def discover_document_files(intake_root: str | Path) -> list[Path]:
    root = Path(intake_root).resolve()
    if not root.exists():
        return []
    return sorted(path for path in root.rglob("*") if path.is_file())


def default_pdf_text_extractor(path: Path) -> str | None:
    try:
        import pdfplumber
    except ImportError:
        return None

    extracted_parts: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                extracted_parts.append(text)

    if not extracted_parts:
        return None
    return "\n".join(extracted_parts)


def store_extracted_text(workspace: Path, document_id: str, text: str) -> Path:
    target_dir = (workspace / "02-normalized" / "documents").resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / f"{document_id}.txt"
    target_path.write_text(text, encoding="utf-8")
    return target_path


def ingest_documents(
    intake_root: str | Path,
    workspace: str | Path,
    db_path: str | Path,
    *,
    pdf_text_extractor: Callable[[Path], str | None] | None = None,
    ocr_extractor: Callable[[Path], str | None] | None = None,
) -> dict[str, int]:
    intake_path = Path(intake_root).resolve()
    workspace_path = Path(workspace).resolve()
    discovered_files = discover_document_files(intake_path)

    registered = 0
    duplicates = 0
    unsupported = 0
    errors = 0

    for source_path in discovered_files:
        extension = source_path.suffix.lower()
        if extension not in SUPPORTED_DOCUMENT_EXTENSIONS:
            unsupported += 1
            continue

        try:
            source_hash = sha256_file(source_path)
            if find_document_by_source_hash(source_hash, db_path=db_path):
                duplicates += 1
                continue

            document_id = f"doc_{sha256_text(f'{source_hash}|{source_path.name}')[:20]}"
            now_iso = datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
            media_type = mimetypes.guess_type(source_path.name)[0] or "application/octet-stream"
            ocr_required = extension in OCR_DOCUMENT_EXTENSIONS and ocr_extractor is None

            insert_document(
                {
                    "document_id": document_id,
                    "source_path": str(source_path),
                    "source_hash": source_hash,
                    "source_type": "file_import",
                    "original_filename": source_path.name,
                    "media_type": media_type,
                    "imported_at": now_iso,
                    "document_class": "unknown",
                    "language": None,
                    "page_count": None,
                    "ocr_required": ocr_required,
                    "status": "active",
                },
                db_path=db_path,
            )

            extracted_text: str | None = None
            extractor_version: str | None = None
            if extension == ".pdf":
                extractor_version = "pdfplumber"
                extracted_text = (pdf_text_extractor or default_pdf_text_extractor)(source_path)
            elif extension in OCR_DOCUMENT_EXTENSIONS and ocr_extractor is not None:
                extractor_version = "ocr_hook"
                extracted_text = ocr_extractor(source_path)

            if extracted_text:
                extracted_fields = extract_document_fields(extracted_text, source_path.name)
                extracted_path = store_extracted_text(workspace_path, document_id, extracted_text)
                insert_document_extraction(
                    {
                        "extraction_id": f"extract_{document_id}",
                        "document_id": document_id,
                        "extractor_version": extractor_version,
                        "extracted_at": now_iso,
                        "supplier_name": extracted_fields.supplier_name,
                        "invoice_number": extracted_fields.invoice_number,
                        "invoice_date": extracted_fields.invoice_date,
                        "net_amount": extracted_fields.net_amount,
                        "vat_amount": extracted_fields.vat_amount,
                        "gross_amount": extracted_fields.gross_amount,
                        "currency": extracted_fields.currency,
                        "confidence_overall": extracted_fields.confidence_overall,
                        "extracted_text_path": str(extracted_path),
                        "confidence_fields_json": extracted_fields.confidence_fields_json,
                        "review_required": False,
                    },
                    db_path=db_path,
                )
                with connection(db_path) as conn:
                    with conn:
                        conn.execute(
                            "UPDATE document SET document_class = ? WHERE document_id = ?",
                            (extracted_fields.document_class, document_id),
                        )

            registered += 1
        except Exception:
            errors += 1

    return {
        "scanned": len(discovered_files),
        "registered": registered,
        "duplicates": duplicates,
        "unsupported": unsupported,
        "errors": errors,
    }
