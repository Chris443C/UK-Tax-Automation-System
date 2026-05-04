# Backlog Item 06 Review - Document Intake Foundation

## Scope
Reviewed document intake scanning, hashing, duplicate detection, metadata registration, extraction hooks, and CLI command behavior.

## Accuracy Review
- Deterministic hash generation (`SHA-256`) implemented per source file.
- Duplicate detection uses source hash matching.
- Processing outcomes are deterministic for a fixed input set.

## Data Handling Review
- Source document provenance is stored in `document` metadata.
- Extracted text is persisted to workspace normalized paths, not emitted in CLI payloads.
- Error-path tests confirm raw extracted text is not surfaced in result summaries.
- No credentials or live integrations required for default tests.

## CLI / API / UI Review
- New command: `intake-documents`.
- Optional `--intake-dir` override works.
- Output includes summary counts (`scanned`, `registered`, `duplicates`, `unsupported`, `errors`).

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
- `python -m pytest -q tests/test_document_intake.py` (pass)
- `python -m pytest -q` (pass)
- `python -m compileall src migrations tests` (pass)

## Findings
- Informational: dependency vulnerabilities remain open.

## Recommendations
- Immediate remediation: dependency vulnerability remediation with full regression rerun.
- Before-MVP remediation: add explicit document-retention and extraction-data cleanup controls.
- Backlog hardening: extend intake to typed classification and stronger document schema validation.

## Assumptions
- OCR integration remains opt-in via injectable hook.
- Workspace text extraction storage is acceptable for local-first MVP operation.
