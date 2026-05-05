# Workstream 2 Completion - Full End-to-End Operator Smoke Script

Date: 2026-05-05

## Scope
Create a reproducible end-to-end operator smoke flow:
bootstrap -> migrate -> import -> intake -> match -> categorise/VAT -> exports.

## Delivered Artifacts
- Script:
  - `scripts/operator-smoke.ps1`
- Synthetic document fixtures:
  - `tests/fixtures/documents/invoice-001.png`
  - `tests/fixtures/documents/receipt-001.png`
- CI-safe pytest smoke wrapper:
  - `tests/test_operator_smoke_script.py`
- Documentation:
  - `docs/operator-smoke-test.md`
  - `README.md`
  - `docs/testing-strategy.md`

## Expected Deterministic Signals
- imported transactions: `2`
- registered documents: `2`
- matched count: `0`
- unmatched transactions: `2`
- unmatched documents: `2`

## Expected Generated Files
- `<workspace>/05-deliverables/exports/transactions_export.csv`
- `<workspace>/05-deliverables/exports/vat_pack.json`
- `<workspace>/05-deliverables/exports/accountant_pack.json`
- `<workspace>/05-deliverables/exports/financial_overview.json`
- `<workspace>/05-deliverables/exports/unresolved_items.json`
- `<workspace>/05-deliverables/smoke_summary.json`

## Validation Evidence
- Focused tests:
  - `python -m pytest -q tests/test_operator_smoke_script.py tests/test_csv_import_and_query.py tests/test_document_intake.py tests/test_matching_pipeline.py tests/test_categorisation_vat.py tests/test_exports.py`
- Full tests:
  - `python -m pytest -q`
- Compile checks:
  - `python -m compileall src`
- Dependency audit:
  - `python -m pip_audit`

## Acceptance Criteria Check
- Script runs end-to-end with project setup and synthetic fixtures.
- Outputs are deterministic and documented.
- Smoke path is covered by CI-safe pytest wrapper with no external credentials.
