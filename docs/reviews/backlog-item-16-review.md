# Backlog Item 16 Review - Payroll Support

## Scope
Reviewed payroll migration, payroll CSV ingestion, PAYE/NIC evidence classification, FPS/EPS reminders, and payroll review-case generation.

## Accuracy Review
- Payroll ingestion is deterministic by CSV row content and generated IDs.
- Reminder generation is deterministic by period key.
- Evidence classification rules are explicit and test-covered.

## Data Handling Review
- Payroll records are stored locally in structured table form.
- No external submission integrations are invoked in this phase.
- Review-case generation avoids raw payroll payload exposure.

## CLI / API / UI Review
- Added payroll import, reminder, and review-summary commands.
- Commands return structured payloads for operational automation.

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
- `python -m pytest -q tests/test_payroll_support.py tests/test_cli_payroll_support.py` (pass)
- `python -m pytest -q` (pass)
- `python -m compileall src migrations tests` (pass)

## Findings
- Informational: dependency vulnerabilities remain open.

## Recommendations
- Immediate remediation: dependency updates with regression rerun.
- Before-MVP remediation: extend payroll import validation for statutory field completeness and period uniqueness.
- Backlog hardening: add payroll filing-state tracking integration with review dashboard.

## Assumptions
- Payroll CSV schema is controlled and includes pay period/date/name/gross/PAYE/NIC/net.
- This phase intentionally excludes live payroll submission APIs.
