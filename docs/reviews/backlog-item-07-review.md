# Backlog Item 07 Review - Deterministic Matching Pipeline

## Scope
Reviewed candidate scoring, match decision thresholds, unresolved handling, persistence of match provenance, and unmatched-item query outputs.

## Accuracy Review
- Matching logic uses deterministic rule weights and fixed thresholds.
- Near-tie handling prevents unsafe auto-resolution of ambiguous candidates.
- Low-confidence candidates remain unresolved.

## Data Handling Review
- Matching reads transaction/document metadata and extraction fields only.
- Match outputs store IDs, confidence, and reason codes, preserving provenance links.
- No raw document text is emitted by matching commands.

## CLI / API / UI Review
- Added:
  - `match-documents`
  - `list-unmatched-transactions`
  - `list-unmatched-documents`
- Output includes summary counts and structured result payloads.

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
- `python -m pytest -q tests/test_matching_pipeline.py tests/test_cli_matching_commands.py` (pass)
- `python -m pytest -q` (pass)
- `python -m compileall src migrations tests` (pass)

## Findings
- Informational: dependency vulnerabilities remain open.

## Recommendations
- Immediate remediation: dependency hardening and full-suite rerun.
- Before-MVP remediation: add configurable threshold profile per entity/risk tolerance.
- Backlog hardening: add explicit review queue integration for unresolved matches.

## Assumptions
- Matching operates on available extraction metadata (`invoice_date`, `invoice_number`, `supplier_name`, `gross/net amount`).
- More advanced NLP/heuristics remain out of scope until later backlog phases.
