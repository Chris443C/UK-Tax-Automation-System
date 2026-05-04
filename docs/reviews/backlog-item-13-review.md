# Backlog Item 13 Review - Document Automation Expansion

## Scope
Reviewed new document extraction automation, confidence scoring, intake integration, and persistence of extracted structured fields.

## Accuracy Review
- Extraction uses deterministic regex-based parsing rules.
- Normalization covers common invoice/receipt date and amount formats.
- Confidence scoring is explicit and reproducible from field coverage.

## Data Handling Review
- Extracted fields are persisted as structured metadata.
- No raw full-text payloads are emitted in command output.
- Confidence metadata supports safe review triage without over-claiming certainty.

## CLI / API / UI Review
- Intake path now enriches `document_extraction` rows with automation outputs.
- Existing intake CLI remains compatible with optional extraction hooks.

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
- `python -m pytest -q tests/test_document_automation.py tests/test_document_intake.py` (pass)
- `python -m pytest -q` (pass)
- `python -m compileall src migrations tests` (pass)

## Findings
- Informational: dependency vulnerabilities remain open.

## Recommendations
- Immediate remediation: dependency updates and rerun.
- Before-MVP remediation: extend extractor patterns for additional invoice/receipt variants.
- Backlog hardening: add extractor-version tracking and benchmark corpus regression tests.

## Assumptions
- Regex-based extraction is acceptable as a deterministic MVP automation layer.
- Confidence scoring is heuristic and must not be treated as accountant approval.
