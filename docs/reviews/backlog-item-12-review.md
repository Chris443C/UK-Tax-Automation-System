# Backlog Item 12 Review - Ingestion Quality Improvements

## Scope
Reviewed adapter-driven CSV mapping, delimiter/date parsing robustness, import deduplication logic, and CLI validation compatibility.

## Accuracy Review
- Adapter presets produce deterministic mapping defaults.
- Split credit/debit columns are combined deterministically into signed amounts.
- Multi-format date parsing is explicit and bounded by configured format list.
- Deduplication prevents duplicate normalized records by fingerprint.

## Data Handling Review
- Import logic remains local-first and file-based.
- No raw financial rows are logged in validation/error paths.
- Duplicate handling preserves source-data traceability while avoiding repeated normalized inserts.

## CLI / API / UI Review
- `import-csv` now supports adapter and split amount modes.
- Validation errors remain actionable and fail-fast.
- Existing strict CLI behavior remains test-covered.

## Supply Chain / Dependency Review
- Ran `python -m pip_audit`.
- Findings remain:
  - `pip`: CVE-2025-8869, CVE-2026-1703, CVE-2026-3219
  - `pygments`: CVE-2026-4539
  - `python-dotenv`: CVE-2026-28684
  - `requests`: CVE-2026-25645
  - `urllib3`: CVE-2026-21441
- No automatic dependency upgrades were applied.

## Test Evidence
- `python -m pytest -q tests/test_ingestion_quality.py tests/test_csv_import_and_query.py tests/test_cli_validation.py` (pass)
- `python -m pytest -q` (pass)
- `python -m compileall src migrations tests` (pass)

## Findings
- Informational: dependency vulnerabilities remain open.

## Recommendations
- Immediate remediation: dependency updates and rerun.
- Before-MVP remediation: add adapter-specific schema conformance tests for more bank exports.
- Backlog hardening: add ingestion anomaly metrics into dashboard layer.

## Assumptions
- Current adapter presets are starter templates and can be expanded incrementally.
- Deduplication key scope (`import_fingerprint`) is acceptable for current transaction identity semantics.
