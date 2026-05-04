# Backlog Item 05 Review - CLI Validation Hardening

## Scope
Reviewed CLI limit validation, CSV mapping validation, and failure-path behavior for user-facing command input handling.

## Accuracy Review
- Negative limits are explicitly rejected.
- Zero-limit semantics are deterministic and test-covered.
- CSV mapping checks reduce silent import misconfiguration risk.

## Data Handling Review
- Validation logic does not expose raw CSV row contents.
- Error messages include only mapping/header names and file-path context.
- No credential/sensitive data pathways were added.

## CLI / API / UI Review
- `list-transactions` no longer permits invalid negative limits.
- `import-csv` now fails early for missing/blank/duplicate/nonexistent column mappings.
- CLI error messages are actionable and non-verbose for expected user errors.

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
- `python -m pytest -q tests/test_cli_validation.py tests/test_cli_negative_paths.py tests/test_csv_import_and_query.py` (pass)
- `python -m pytest -q` (pass)
- `python -m compileall src migrations tests` (pass)

## Findings
- Informational: dependency vulnerabilities remain open.

## Recommendations
- Immediate remediation: resolve vulnerable runtime dependencies and rerun full validation.
- Before-MVP remediation: include CLI validation checks in CI smoke command matrix.
- Backlog hardening: extend structured validation into future document-intake and matching commands.

## Assumptions
- CLI is expected to return exit code `2` for input-validation failures.
- CSV imports continue to use explicit operator-provided column mappings.
