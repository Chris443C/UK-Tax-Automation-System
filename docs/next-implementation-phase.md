# Next Implementation Phase Plan

Date: 2026-05-05

## Purpose
This document defines the immediate post-backlog implementation phase after completion of prioritized backlog items `01` through `18`.

It captures:
- current documentation/repo status
- next implementation priorities
- execution steps
- acceptance criteria

## Current Status Snapshot
- Prioritized backlog items `01` to `18`: completed and pushed to `main`
- Core implementation docs: present
- Item completion notes (`backlog-item-01` through `backlog-item-18`): present
- Item review notes (`backlog-item-01` through `backlog-item-18`): present
- Post-backlog hardening notes/reviews: present

Outstanding working-tree hygiene items (currently untracked):
- `sample.csv`
- `tests/fixtures/sample.csv`
- `docs/review-remediation-plan.md`

## Phase Objectives
1. Clean repo hygiene and establish a clean `git status`.
2. Add and validate a full operator end-to-end smoke script.
3. Start live integration readiness in sandbox mode (HMRC/Open Banking), with explicit opt-in credentials and mock-first tests.

## Progress
- Workstream 1: Completed (2026-05-05)
- Workstream 2: Completed (2026-05-05)
- Workstream 3: Completed (2026-05-05)

## Phase Status
- Completed (2026-05-05)

## Workstream 1 - Clean Repo Hygiene (Recommended First)

### Scope
Resolve the untracked files and make repository state explicit and intentional.

### Tasks
1. Classify each untracked file as one of:
   - keep and commit
   - keep local but ignore
   - delete
2. For `sample.csv` and `tests/fixtures/sample.csv`:
   - keep exactly one canonical synthetic fixture in `tests/fixtures/` if needed
   - remove duplicates and ambiguous copies
3. For `docs/review-remediation-plan.md`:
   - either commit as historical planning context, or merge useful content into current docs and remove it
4. Update `.gitignore` only when local-only artifacts must remain untracked.
5. Verify repository ends in clean state.

### Acceptance Criteria
- `git status` shows no accidental untracked artifacts.
- Fixture policy is clear and consistent.
- Any retained planning doc is either committed or intentionally excluded with documented rationale.

## Workstream 2 - Full End-to-End Operator Smoke Script

### Scope
Create a single reproducible script that exercises the main local operator flow:
bootstrap -> migrate -> import -> intake -> match -> categorise/VAT -> exports.

### Tasks
1. Add script (PowerShell first, optional bash equivalent) under `scripts/`.
2. Script flow:
   1. Set isolated temp workspace (`UK_ACCOUNTING_WORKSPACE`, optional `UK_ACCOUNTING_DB_PATH`).
   2. Run migrations.
   3. Import synthetic CSV fixture.
   4. Ingest synthetic documents fixture set.
   5. Run matching pipeline.
   6. Run categorisation/VAT summary.
   7. Generate export pack.
3. Capture expected outputs:
   - expected command success criteria
   - expected generated files/paths
   - expected unresolved/match summary signals
4. Add one pytest smoke test wrapper (or equivalent) that runs the script in CI-safe mode.
5. Document how operators run it manually.

### Acceptance Criteria
- Script runs end-to-end on a clean machine with project setup.
- Outputs are deterministic with synthetic fixtures.
- Expected outputs are documented in `docs/testing-strategy.md` (or a dedicated smoke-test doc).
- CI can execute the smoke path without external credentials.

## Workstream 3 - Live Integration Readiness (Sandbox + Mock-First)

### Scope
Prepare HMRC/Open Banking integrations for safe staged activation without breaking local/offline defaults.

### Tasks
1. Define integration mode flags:
   - default `mock/offline`
   - explicit `sandbox/live` opt-in only
2. Credential model:
   - environment-variable based configuration only
   - clear missing-credential errors
   - no secrets in logs, exports, or fixtures
3. HMRC readiness:
   - sandbox obligation fetch and status sync path
   - dry-run submission path before any real submission gate
4. Open Banking readiness:
   - sandbox connector handshake/status checks
   - deterministic mock transaction payload fixtures
5. Testing:
   - mock-first unit/integration tests as default
   - sandbox tests behind explicit opt-in markers
6. Documentation:
   - setup, credential requirements, safety controls, and rollback behavior

### Acceptance Criteria
- Default test suite remains fully offline-safe.
- Sandbox flows are explicit opt-in and fail safely when credentials are absent.
- No credential leakage in logs or artifacts.
- Integration behavior is documented with operator-safe runbooks.

## Execution Order
1. Workstream 1: Repo hygiene
2. Workstream 2: End-to-end smoke script
3. Workstream 3: Live integration readiness

## Definition of This Phase Done
- Repo state is clean and intentional.
- Operator smoke script exists, is documented, and passes in CI/local.
- Sandbox integration readiness is implemented with explicit opt-in controls and mock-first coverage.

## Risk Controls
- Maintain local-first defaults.
- Keep deterministic financial processing.
- Use synthetic data in all automated validations.
- Never commit credentials, live financial data, or generated sensitive artifacts.
