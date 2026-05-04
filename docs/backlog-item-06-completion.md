# Backlog Item 06 Completion - Document Intake Foundation

## Delivered
- Added document intake engine with:
  - intake folder scanning
  - SHA-256 source hashing
  - document registration and provenance capture
  - duplicate detection by hash
  - PDF extraction support and OCR hook integration
  - extracted text storage path registration
- Added repository write helpers for `document` and `document_extraction`.
- Added CLI command `intake-documents`.
- Added offline-safe regression tests with mocked extraction hooks.

## Files Changed
- `src/uk_accounting/engine/documents/__init__.py`
- `src/uk_accounting/engine/documents/intake.py`
- `src/uk_accounting/storage/repositories.py`
- `src/uk_accounting/cli/main.py`
- `tests/test_document_intake.py`
- `README.md`
- `docs/prioritized-build-backlog.md`
- `docs/IMPLEMENTATION_NOTES.md`
- `docs/document-intake.md`

## Validation
- `python -m pytest -q tests/test_document_intake.py`
- `python -m pytest -q`
- `python -m compileall src migrations tests`
- `python -m pip_audit`

## Result
Backlog item 06 is complete. Local documents can now be scanned, hashed, registered, de-duplicated, and prepared for matching with safe extraction hooks.
