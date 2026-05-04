# Backlog Item 08 Review - Categorisation and VAT Treatment

## Scope
Reviewed categorisation rule precedence, VAT treatment mapping, fallback review behavior, summary aggregation, and CLI command integration.

## Accuracy Review
- Rule precedence is explicit and deterministic.
- Fallback cases become review-required instead of silent assumptions.
- VAT calculations are deterministic and test-covered for active rule paths.

## Data Handling Review
- Processing uses stored transaction metadata and amounts.
- No raw document text or credentials are exposed.
- Outputs remain structured and local-first.

## CLI / API / UI Review
- Added `categorise-vat` and `vat-summary`.
- Commands return structured summaries suitable for accountant review workflows.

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
- `python -m pytest -q tests/test_categorisation_vat.py tests/test_cli_categorisation_vat.py` (pass)
- `python -m pytest -q` (pass)
- `python -m compileall src migrations tests` (pass)

## Findings
- Informational: dependency vulnerabilities remain open.

## Recommendations
- Immediate remediation: dependency security updates and regression rerun.
- Before-MVP remediation: make rule sets configurable from workspace policy files with change audit logs.
- Backlog hardening: add edge-case VAT tests for reverse charge/exempt/zero-rated expansions.

## Assumptions
- Current rule set is a deterministic MVP baseline and not a complete accounting policy.
- Fallback review flow will be connected to the review queue layer in backlog item 10.
