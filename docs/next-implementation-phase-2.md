# Next Implementation Phase 2 Plan

Date: 2026-05-05

## Purpose
Define the next implementation phase after completion of:
- prioritized backlog items `01` through `18`
- next implementation phase workstreams `1` through `3`

This phase focuses on moving integration readiness scaffolding toward controlled sandbox-operational capability while preserving local-first and offline-safe defaults.

## Current Baseline
- Backlog `01-18`: complete
- Phase 1 (repo hygiene, operator smoke, integration readiness): complete
- Branch protection and CI gates: active

## Progress
- Workstream 1 - HMRC Sandbox Adapter Implementation: Completed (2026-05-05)
- Workstream 2 - Open Banking Sandbox Adapter Implementation: Completed (2026-05-05)
- Workstream 3 - Integration Observability and Retry Controls: Completed (2026-05-05)
- Workstream 4 - Sandbox-Only Opt-In E2E Integration Smoke: Completed (2026-05-05)
- Workstream 5 - Release Hardening for Sandbox Beta: Completed (2026-05-05)

## Phase Status
- Completed (2026-05-05)

## Phase Objectives
1. Implement HMRC VAT sandbox adapter paths behind existing mode gates.
2. Implement Open Banking sandbox adapter paths behind existing mode gates.
3. Add integration observability, retry controls, and idempotency safeguards.
4. Add sandbox-only opt-in end-to-end integration smoke coverage.
5. Complete release hardening for beta-ready sandbox operations.

## Workstream 1 - HMRC Sandbox Adapter Implementation

### Scope
Replace HMRC sandbox stubs with structured adapter flows while preserving mock default mode.

### Tasks
1. Add HMRC sandbox client abstraction and request/response mapping.
2. Route `hmrc-vat-sync` sandbox mode through adapter layer.
3. Keep `mock` mode behavior unchanged and default.
4. Preserve dry-run-first behavior for submission flow.
5. Keep live mode gated and disabled by default.

### Acceptance Criteria
- Sandbox mode uses adapter path, not static stub.
- Missing credentials fail safely with actionable errors.
- Mock mode remains default and offline-safe.
- No secret values leak in logs/payloads.

## Workstream 2 - Open Banking Sandbox Adapter Implementation

### Scope
Replace Open Banking sandbox status stubs with adapter-backed handshake/status and controlled mock ingestion mapping.

### Tasks
1. Add Open Banking sandbox connector abstraction.
2. Implement handshake/status path in sandbox mode.
3. Add deterministic mapping from sandbox-style payloads into normalized transaction import flow.
4. Keep `mock` default mode and deterministic fixtures.
5. Keep live mode explicitly gated.

### Acceptance Criteria
- Sandbox mode uses adapter path for status/handshake.
- Deterministic payload mapping is test-covered.
- Default tests remain offline-safe and credential-free.

## Workstream 3 - Integration Observability and Retry Controls

### Scope
Provide operator-grade visibility and safe retry behavior for HMRC/Open Banking flows.

### Tasks
1. Add integration run logs/events with timestamps and operation type.
2. Add idempotency keys for submission/sync operations where applicable.
3. Add bounded retry/backoff policy for sandbox adapter operations.
4. Add failure classification for actionable operator review.
5. Surface integration health summary via CLI/dashboard output.

### Acceptance Criteria
- Integration operations are traceable and auditable.
- Retries are controlled and deterministic.
- Duplicate submissions are prevented by idempotency safeguards.

## Workstream 4 - Sandbox-Only Opt-In E2E Integration Smoke

### Scope
Add integration-level smoke path that exercises sandbox adapters while staying opt-in and non-default.

### Tasks
1. Add sandbox smoke test marker and runner path.
2. Add synthetic/non-sensitive sandbox fixtures and expected outcomes.
3. Execute HMRC sandbox sync + controlled submission dry-run path.
4. Execute Open Banking sandbox handshake/status path.
5. Keep default CI and default local test suite unchanged/offline-safe.

### Acceptance Criteria
- Sandbox smoke runs only when explicitly enabled.
- Default suite remains offline-safe.
- Expected outputs are deterministic and documented.

## Workstream 5 - Release Hardening for Sandbox Beta

### Scope
Prepare release-quality documentation, controls, and rollback procedures for sandbox-operational usage.

### Tasks
1. Expand integration runbooks with failure/recovery playbooks.
2. Add release checklist for sandbox integration readiness.
3. Add rollback drill steps and validation checks.
4. Add known limitations and operational guardrails.
5. Prepare release notes template for sandbox beta.

### Acceptance Criteria
- Runbooks are operator-actionable.
- Rollback and recovery are documented and testable.
- Release checklist is complete and reproducible.

## Execution Order
1. Workstream 1 - HMRC Sandbox Adapter Implementation
2. Workstream 2 - Open Banking Sandbox Adapter Implementation
3. Workstream 3 - Integration Observability and Retry Controls
4. Workstream 4 - Sandbox-Only Opt-In E2E Integration Smoke
5. Workstream 5 - Release Hardening for Sandbox Beta

## Definition of Phase Done
- HMRC and Open Banking sandbox adapters are implemented behind explicit mode gates.
- Observability, retry, and idempotency controls are in place and test-covered.
- Sandbox opt-in integration smoke is implemented and documented.
- Sandbox beta release hardening docs and runbooks are complete.

## Risk Controls
- Maintain local-first defaults.
- Keep deterministic financial processing.
- Keep `mock` mode as default for all integration surfaces.
- Require explicit opt-in for sandbox/live paths.
- Never commit credentials, live financial records, or sensitive generated artifacts.
- Keep default CI/test path fully offline-safe.
