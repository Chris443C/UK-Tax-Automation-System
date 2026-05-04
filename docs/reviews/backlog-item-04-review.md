# Backlog Item 04 Review - Exact Monetary Precision

## Scope
Reviewed CSV monetary parsing, normalized transaction persistence, query rendering, and migration updates for exact monetary handling.

## Accuracy Review
- Float-based money arithmetic removed from active ingestion/query paths.
- Amount parsing now uses `Decimal`.
- Minor-unit conversion enforces 2-decimal precision.
- Query output reconstructs decimal strings from integer minor units.

## Data Handling Review
- No sensitive real financial data added.
- Test coverage uses synthetic fixtures only.
- Migration backfills existing rows to new minor-unit columns.

## CLI / API / UI Review
- CLI import continues to emit counts and DB path while preserving exact amount values in stored records.
- Query output remains human-readable (`"0.10"`, `"-0.20"`) while internally preserving exact minor units.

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
- `python -m pytest -q tests/test_monetary_precision.py tests/test_csv_import_and_query.py` (pass)
- `python -m pytest -q` (pass)
- `python -m compileall src migrations tests` (pass)

## Findings
- Informational: dependency vulnerabilities remain open.

## Recommendations
- Immediate remediation: patch vulnerable dependencies and rerun full suite.
- Before-MVP remediation: add CI monetary precision invariants and dependency scan gating.
- Backlog hardening: propagate minor-unit strategy to VAT/export/report pipelines.

## Assumptions
- Monetary inputs are represented with at most 2 decimal places in current ingestion scope.
- Existing downstream consumers can accept string amount outputs from query APIs.
