# Testing Strategy

## Objectives
- Provide deterministic regression coverage for MVP-visible behaviors.
- Keep tests local-first and offline-safe.
- Use synthetic fixtures only.

## Current Coverage
- Settings and path resolution (`UK_ACCOUNTING_WORKSPACE`, `UK_ACCOUNTING_DB_PATH`)
- Migration execution and idempotency
- Workspace bootstrap creation and idempotency
- CSV import parsing and normalization path
- Transaction query output with filters
- End-to-end CSV ingestion into SQLite through migration + CLI import path
- Negative-path CLI behavior and missing/invalid input handling
- Source-tree import hygiene for canonical package usage
- Operator end-to-end smoke flow via PowerShell script wrapper (`tests/test_operator_smoke_script.py`)
- Open Banking sandbox adapter handshake and deterministic payload-to-normalized mapping
- Integration observability:
  - run event logging
  - retry/backoff behavior
  - idempotency and duplicate-submission prevention
  - integration health dashboard output

## Fixture Policy
- Use synthetic fixtures in `tests/fixtures/`.
- Canonical CSV import fixture: `tests/fixtures/sample.csv`.
- Avoid duplicate root-level fixture copies (for example `sample.csv` at repository root).
- Do not commit real financial data, statements, invoices, or receipts.

## Commands
```powershell
python -m pytest -q
python -m compileall src migrations tests
python -m pip_audit
```

Focused smoke validation:
```powershell
python -m pytest -q tests/test_operator_smoke_script.py
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\operator-smoke.ps1
```

Sandbox marker validation:
```powershell
python -m pytest -q -m sandbox_opt_in
```

Integration sandbox smoke (opt-in only):
```powershell
python -m pytest -q -m integration_sandbox_smoke
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\integration-sandbox-smoke.ps1 -EnableSandboxSmoke
```

## Scope Boundaries
- External integrations (HMRC/Open Banking/OCR providers) remain out of default tests unless mocked.
- Network access is not required for standard regression suite execution.
- Smoke script fixtures are synthetic and do not require external credentials.
- Sandbox integration tests are behind `@pytest.mark.sandbox_opt_in` and require `UK_ACCOUNTING_ENABLE_SANDBOX_TESTS=1`.
- Integration smoke tests are behind `@pytest.mark.integration_sandbox_smoke` and require `UK_ACCOUNTING_ENABLE_SANDBOX_SMOKE=1`.
