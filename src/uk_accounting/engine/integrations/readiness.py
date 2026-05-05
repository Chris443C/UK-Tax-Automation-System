from __future__ import annotations

import os
from collections.abc import Mapping

ALLOWED_INTEGRATION_MODES = {"mock", "sandbox", "live"}


class IntegrationConfigError(RuntimeError):
    pass


def resolve_integration_mode(*, env_var: str, explicit_mode: str | None, default_mode: str = "mock") -> str:
    raw = explicit_mode if explicit_mode is not None else os.getenv(env_var, default_mode)
    mode = raw.strip().lower()
    if mode == "offline":
        mode = "mock"
    if mode not in ALLOWED_INTEGRATION_MODES:
        allowed = ", ".join(sorted(ALLOWED_INTEGRATION_MODES))
        raise IntegrationConfigError(f"Invalid mode '{raw}' for {env_var}. Allowed values: {allowed}.")
    return mode


def required_credential_names(provider: str, mode: str) -> list[str]:
    normalized_provider = provider.strip().lower()
    if normalized_provider == "hmrc":
        if mode == "sandbox":
            return [
                "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_ID",
                "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_SECRET",
            ]
        if mode == "live":
            return [
                "UK_ACCOUNTING_HMRC_LIVE_CLIENT_ID",
                "UK_ACCOUNTING_HMRC_LIVE_CLIENT_SECRET",
            ]
        return []
    if normalized_provider == "open_banking":
        if mode == "sandbox":
            return [
                "UK_ACCOUNTING_OPEN_BANKING_SANDBOX_CLIENT_ID",
                "UK_ACCOUNTING_OPEN_BANKING_SANDBOX_CLIENT_SECRET",
            ]
        if mode == "live":
            return [
                "UK_ACCOUNTING_OPEN_BANKING_LIVE_CLIENT_ID",
                "UK_ACCOUNTING_OPEN_BANKING_LIVE_CLIENT_SECRET",
            ]
        return []
    raise IntegrationConfigError(f"Unsupported integration provider '{provider}'.")


def credential_state(
    *,
    provider: str,
    mode: str,
    environ: Mapping[str, str] | None = None,
) -> dict[str, str]:
    values = environ or os.environ
    state: dict[str, str] = {}
    for env_name in required_credential_names(provider, mode):
        state[env_name] = "present" if values.get(env_name) else "missing"
    return state


def require_credentials(
    *,
    provider: str,
    mode: str,
    environ: Mapping[str, str] | None = None,
) -> dict[str, str]:
    state = credential_state(provider=provider, mode=mode, environ=environ)
    missing = [name for name, status in state.items() if status == "missing"]
    if missing:
        names = ", ".join(missing)
        raise IntegrationConfigError(
            f"{provider} mode '{mode}' requires credentials via environment variables: {names}."
        )
    return state


def sandbox_tests_enabled(environ: Mapping[str, str] | None = None) -> bool:
    values = environ or os.environ
    return values.get("UK_ACCOUNTING_ENABLE_SANDBOX_TESTS") == "1"
