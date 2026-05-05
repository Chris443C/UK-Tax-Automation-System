from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(slots=True)
class HMRCSandboxFetchRequest:
    vrn: str | None = None


class HMRCSandboxClient(Protocol):
    def fetch_vat_obligations(self, request: HMRCSandboxFetchRequest) -> list[dict[str, str]]:
        """Return obligations mapped to internal obligation shape."""


def map_hmrc_obligation(raw: dict[str, Any]) -> dict[str, str]:
    period_key = str(raw.get("periodKey") or raw.get("period_key") or "unknown").strip()
    due_date = str(raw.get("due") or raw.get("due_date") or "").strip()
    status_code = str(raw.get("status") or "O").strip().upper()
    status = "open" if status_code in {"O", "OPEN"} else "submitted"
    obligation_id = str(raw.get("obligation_id") or "").strip()
    if not obligation_id:
        obligation_id = f"hmrc-{period_key.lower()}-{hashlib.sha256(due_date.encode('utf-8')).hexdigest()[:6]}"

    return {
        "obligation_id": obligation_id,
        "obligation_type": "vat_return",
        "period_key": period_key,
        "due_date": due_date,
        "status": status,
        "source": "hmrc_sandbox_adapter",
    }


class StaticHMRCSandboxClient:
    """Offline-safe sandbox adapter shape used by default tests and local runs."""

    def __init__(self, payload: list[dict[str, Any]] | None = None) -> None:
        self._payload = payload or [
            {
                "periodKey": "2026-Q1",
                "due": "2026-05-07",
                "status": "O",
            },
            {
                "periodKey": "2026-Q2",
                "due": "2026-08-07",
                "status": "O",
            },
        ]
        self.last_request: HMRCSandboxFetchRequest | None = None

    def fetch_vat_obligations(self, request: HMRCSandboxFetchRequest) -> list[dict[str, str]]:
        self.last_request = request
        return [map_hmrc_obligation(item) for item in self._payload]
