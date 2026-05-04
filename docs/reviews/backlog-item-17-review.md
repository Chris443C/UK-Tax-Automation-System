# Backlog Item 17 Review - Sole Trader / MTD IT Mode

## Scope
Reviewed sole-trader profile conversion, MTD IT ruleset metadata creation, quarterly/annual update generation, and CLI command behavior.

## Accuracy Review
- Update summaries derive deterministically from transaction minor-unit values.
- Quarter bucketing logic is explicit and test-covered.
- Output schemas are stable JSON artifacts.

## Data Handling Review
- Sole-trader profile updates are local workspace file edits.
- MTD IT outputs are local deliverable files with summary totals only.
- No external submission credentials or services are required.

## CLI / API / UI Review
- Added enable and prepare commands for sole-trader and MTD IT flows.
- Commands are deterministic and offline-safe.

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
- `python -m pytest -q tests/test_sole_trader_mtd_it.py tests/test_cli_sole_trader_mtd_it.py` (pass)
- `python -m pytest -q` (pass)
- `python -m compileall src migrations tests` (pass)

## Findings
- Informational: dependency vulnerabilities remain open.

## Recommendations
- Immediate remediation: dependency patching and rerun.
- Before-MVP remediation: add entity-mode-specific validation checks and explicit migration helpers for existing profiles.
- Backlog hardening: attach MTD IT update artifacts to review queue for sign-off workflow.

## Assumptions
- Tax year preparation summaries are acceptable MVP artifacts without live MTD IT submission.
