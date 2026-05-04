# Backlog Item 14 Review - HMRC VAT Integration (Offline Scaffold)

## Scope
Reviewed mock obligation sync, status querying, controlled submission logic, and submission-audit signal logging.

## Accuracy Review
- Obligation sync is deterministic for provided/mock inputs.
- Submission requires explicit confirmation to avoid accidental workflow advancement.
- Status updates and references are persisted in filing obligation records.

## Data Handling Review
- No live HMRC credentials or API traffic required.
- Submission logs are metadata-only audit entries.
- Offline-safe defaults are preserved.

## CLI / API / UI Review
- Added:
  - `hmrc-vat-sync`
  - `hmrc-vat-status`
  - `hmrc-vat-submit`
- CLI outputs structured payloads with explicit submission outcome.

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
- `python -m pytest -q tests/test_hmrc_vat_integration.py tests/test_cli_hmrc_vat.py` (pass)
- `python -m pytest -q` (pass)
- `python -m compileall src migrations tests` (pass)

## Findings
- Informational: dependency vulnerabilities remain open.

## Recommendations
- Immediate remediation: dependency updates and rerun.
- Before-MVP remediation: introduce environment-gated live HMRC connector interface with explicit credential vaulting.
- Backlog hardening: add signed submission artifact logs for future live workflows.

## Assumptions
- Current implementation intentionally models behavior without production HMRC connectivity.
- Live submission handling is deferred until secure credentialed integration is approved.
