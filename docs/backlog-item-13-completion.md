# Backlog Item 13 Completion - Document Automation Expansion

## Delivered
- Added deterministic invoice/receipt field extraction logic.
- Added extracted-field confidence scoring (per-field and overall).
- Persisted enriched extraction fields into `document_extraction`.
- Updated intake flow to classify documents and store extracted confidence metadata.
- Added focused tests for extraction behavior and intake persistence.

## Files Changed
- `src/uk_accounting/engine/documents/automation.py`
- `src/uk_accounting/engine/documents/intake.py`
- `src/uk_accounting/storage/repositories.py`
- `tests/test_document_automation.py`
- `README.md`
- `docs/prioritized-build-backlog.md`
- `docs/IMPLEMENTATION_NOTES.md`
- `docs/document-automation.md`

## Validation
- `python -m pytest -q tests/test_document_automation.py tests/test_document_intake.py`
- `python -m pytest -q`
- `python -m compileall src migrations tests`
- `python -m pip_audit`

## Result
Backlog item 13 is complete. Document extraction now captures richer structured fields and confidence metadata for downstream review workflows.
