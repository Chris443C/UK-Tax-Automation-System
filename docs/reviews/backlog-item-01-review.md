# Backlog Item 01 Review - Configuration and Migration Consistency

## Scope
Reviewed shared configuration path resolution, migration DB targeting, CLI DB targeting, and test coverage for alternate paths and writable-path failures.

## Accuracy Review
- No monetary arithmetic changed in this item.
- Path resolution logic is deterministic and environment-driven.
- Migration and CLI now consume the same DB-path resolver.

## Data Handling Review
- No financial payload content added to logs.
- Changes are limited to path selection and filesystem preparation.
- No credentials or sensitive financial records introduced in code or tests.

## CLI / API / UI Review
- CLI health now reflects the same DB file path migrations target.
- Migration runner supports explicit `--db-path` override.
- Unwritable DB parent now fails with actionable message referencing `UK_ACCOUNTING_DB_PATH`.

## Supply Chain / Dependency Review
- Ran `python -m pip_audit`.
- Findings detected in environment packages:
  - `pip`: CVE-2025-8869, CVE-2026-1703, CVE-2026-3219
  - `pygments`: CVE-2026-4539
  - `python-dotenv`: CVE-2026-28684
  - `requests`: CVE-2026-25645
  - `urllib3`: CVE-2026-21441
- No automatic upgrades were applied in this backlog item.
- No JS lockfiles were detected; CVE Lite check not applicable.

## Test Evidence
- `python -m pytest -q tests/test_backlog_item_01_configuration.py` (pass)
- `python -m pytest -q` (pass)
- `python -m compileall src migrations tests` (pass)

## Findings
- Informational: dependency vulnerabilities detected by `pip_audit` in the current environment.

## Recommendations
- Immediate remediation: upgrade vulnerable runtime dependencies in a dedicated dependency-hardening slice, then rerun full tests.
- Before-MVP remediation: introduce pinned lock workflow for reproducible security updates.
- Backlog hardening: add CI checks for dependency audit and standardized lint toolchain.

## Assumptions
- Migration SQL files remain under `migrations/sql`.
- CLI and migration commands are executed from the repository root or with equivalent path context.
