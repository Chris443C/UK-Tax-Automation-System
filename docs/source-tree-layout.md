# Source Tree Layout

## Canonical Package Tree
The only active Python package tree for runtime features is:

```text
src/uk_accounting/
```

## Legacy Tree Status
- `src/engine/` has been removed to eliminate duplicate implementation drift.
- Runtime imports must use `uk_accounting...` modules only.

## Import Rules
- Use `from uk_accounting...` for all internal imports.
- Do not add new imports from a top-level `engine` package.

## Verification
- Regression tests assert canonical package imports.
- Regression tests assert legacy tree absence.
- CLI smoke test validates `python -m uk_accounting health` behavior after consolidation.
