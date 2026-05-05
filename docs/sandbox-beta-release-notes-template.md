# Sandbox Beta Release Notes Template

Date:
Version:
Branch:
Commit:

## Summary
- Scope of sandbox beta release.
- Key integration capabilities included.

## Included Workstreams
- Workstream 1: HMRC sandbox adapter
- Workstream 2: Open Banking sandbox adapter
- Workstream 3: Integration observability/retry/idempotency
- Workstream 4: Sandbox opt-in integration smoke
- Workstream 5: Release hardening

## Validation Evidence
- Full test result:
- Sandbox opt-in tests:
- Integration smoke result:
- Compile check:
- Dependency audit:

## Operational Guardrails
- Default mode remains `mock`.
- Sandbox/live require explicit opt-in.
- Live gates remain disabled by default.
- No credential values in logs/payloads.

## Known Limitations
- List current sandbox constraints.
- List unsupported live operations.

## Rollback Reference
- `docs/sandbox-beta-rollback-drill.md`

## Follow-Up Actions
- Planned post-beta hardening items.
- Open risks and owners.
