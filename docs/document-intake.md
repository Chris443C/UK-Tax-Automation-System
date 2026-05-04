# Document Intake

## Scope
Document intake adds local ingestion for receipts/invoices/supporting files with provenance tracking.

## Supported Inputs
- PDF: `.pdf`
- Image-based documents: `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`

Unsupported files are skipped and counted.

## Processing Flow
1. Scan intake directory recursively.
2. Hash each supported file using SHA-256.
3. Detect duplicates by `document.source_hash`.
4. Register document metadata/provenance in `document`.
5. Attempt extraction:
   - PDF text extraction (`pdfplumber`) when available or injected mock extractor.
   - OCR extraction via injected OCR hook for images.
6. Store extracted text under `<workspace>/02-normalized/documents/`.
7. Register extraction metadata in `document_extraction`.

## Duplicate Strategy
- Duplicate detection uses source hash equality.
- Duplicate files are not re-registered.

## Privacy and Safety
- No raw document text is printed to CLI.
- Default tests remain offline-safe.
- OCR is optional and mockable.

## CLI Command
```powershell
python -m uk_accounting intake-documents
python -m uk_accounting intake-documents --intake-dir .\workspace\01-intake
```

## Test Coverage
- Intake scan and registration
- Source hash generation
- Duplicate detection
- PDF extraction with mock extractor
- OCR hook with mock extractor
- Missing/unsupported handling
- No raw extracted text leakage in surfaced results
