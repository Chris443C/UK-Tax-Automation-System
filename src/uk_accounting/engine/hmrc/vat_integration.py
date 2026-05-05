from __future__ import annotations

import hashlib
import os
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from uk_accounting.engine.hmrc.sandbox_client import (
    HMRCSandboxClient,
    HMRCSandboxFetchRequest,
    StaticHMRCSandboxClient,
)
from uk_accounting.engine.integrations.readiness import require_credentials, resolve_integration_mode
from uk_accounting.storage.sqlite import connection


def _now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def mock_vat_obligations() -> list[dict[str, str]]:
    return [
        {
            "obligation_id": "hmrc-q1-2026",
            "obligation_type": "vat_return",
            "period_key": "2026-Q1",
            "due_date": "2026-05-07",
            "status": "open",
            "source": "hmrc_mock",
        },
        {
            "obligation_id": "hmrc-q2-2026",
            "obligation_type": "vat_return",
            "period_key": "2026-Q2",
            "due_date": "2026-08-07",
            "status": "open",
            "source": "hmrc_mock",
        },
    ]


def mock_sandbox_vat_obligations() -> list[dict[str, str]]:
    obligations = []
    for item in mock_vat_obligations():
        obligations.append(
            {
                **item,
                "source": "hmrc_sandbox_stub",
            }
        )
    return obligations


def sync_hmrc_vat_obligations(
    db_path: str | Path,
    obligations: list[dict[str, str]] | None = None,
    *,
    mode: str | None = None,
    sandbox_client: HMRCSandboxClient | None = None,
    environ: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    resolved_mode = resolve_integration_mode(
        env_var="UK_ACCOUNTING_HMRC_MODE",
        explicit_mode=mode,
        default_mode="mock",
    )
    environment = environ or os.environ
    credential_info: dict[str, str] = {}
    if resolved_mode in {"sandbox", "live"}:
        credential_info = require_credentials(provider="hmrc", mode=resolved_mode, environ=environment)

    if obligations is not None:
        rows = obligations
    elif resolved_mode == "mock":
        rows = mock_vat_obligations()
    elif resolved_mode == "sandbox":
        client = sandbox_client or StaticHMRCSandboxClient()
        rows = client.fetch_vat_obligations(HMRCSandboxFetchRequest())
    else:
        if environment.get("UK_ACCOUNTING_HMRC_ALLOW_LIVE_SYNC") != "1":
            return {
                "obligations_synced": 0,
                "mode": resolved_mode,
                "credential_state": credential_info,
                "disabled": True,
                "reason": "Live HMRC sync is gated. Set UK_ACCOUNTING_HMRC_ALLOW_LIVE_SYNC=1 to allow.",
            }
        rows = mock_sandbox_vat_obligations()

    synced = 0
    with connection(db_path) as conn:
        with conn:
            for item in rows:
                conn.execute(
                    """
                    INSERT INTO filing_obligation (
                        obligation_id,
                        obligation_type,
                        period_key,
                        due_date,
                        status,
                        source
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(obligation_id) DO UPDATE SET
                        obligation_type = excluded.obligation_type,
                        period_key = excluded.period_key,
                        due_date = excluded.due_date,
                        status = excluded.status,
                        source = excluded.source,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (
                        item["obligation_id"],
                        item["obligation_type"],
                        item.get("period_key"),
                        item["due_date"],
                        item["status"],
                        item.get("source", f"hmrc_{resolved_mode}_stub"),
                    ),
                )
                synced += 1
    return {
        "obligations_synced": synced,
        "mode": resolved_mode,
        "credential_state": credential_info,
    }


def hmrc_vat_status(db_path: str | Path) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                obligation_id,
                obligation_type,
                period_key,
                due_date,
                status,
                source,
                submitted_at,
                reference
            FROM filing_obligation
            WHERE obligation_type = 'vat_return'
            ORDER BY due_date ASC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def submit_vat_return(
    db_path: str | Path,
    *,
    obligation_id: str,
    submitted_by: str,
    confirm: bool,
    mode: str | None = None,
    execute_submission: bool = False,
    environ: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    resolved_mode = resolve_integration_mode(
        env_var="UK_ACCOUNTING_HMRC_MODE",
        explicit_mode=mode,
        default_mode="mock",
    )
    environment = environ or os.environ
    credential_info: dict[str, str] = {}
    if resolved_mode in {"sandbox", "live"}:
        credential_info = require_credentials(provider="hmrc", mode=resolved_mode, environ=environment)

    if not confirm:
        return {
            "submitted": False,
            "reason": "Submission blocked. Re-run with explicit confirm flag.",
            "mode": resolved_mode,
            "dry_run": False,
            "credential_state": credential_info,
        }

    if resolved_mode in {"sandbox", "live"} and not execute_submission:
        return {
            "submitted": False,
            "dry_run": True,
            "reason": "Dry-run only. Re-run with --execute-submission for submission workflow.",
            "mode": resolved_mode,
            "credential_state": credential_info,
        }

    if resolved_mode == "live" and environment.get("UK_ACCOUNTING_HMRC_ALLOW_LIVE_SUBMISSION") != "1":
        return {
            "submitted": False,
            "dry_run": False,
            "reason": "Live submission gate blocked. Set UK_ACCOUNTING_HMRC_ALLOW_LIVE_SUBMISSION=1 to allow.",
            "mode": resolved_mode,
            "credential_state": credential_info,
        }

    submitted_at = _now_iso()
    reference = f"HMRC-{hashlib.sha256(f'{obligation_id}|{submitted_at}'.encode('utf-8')).hexdigest()[:10].upper()}"
    with connection(db_path) as conn:
        with conn:
            update_cursor = conn.execute(
                """
                UPDATE filing_obligation
                SET
                    status = 'submitted',
                    submitted_at = ?,
                    reference = ?
                WHERE obligation_id = ?
                  AND obligation_type = 'vat_return'
                """,
                (submitted_at, reference, obligation_id),
            )
            if update_cursor.rowcount == 0:
                return {
                    "submitted": False,
                    "dry_run": False,
                    "reason": f"Obligation not found: {obligation_id}",
                    "mode": resolved_mode,
                    "credential_state": credential_info,
                }
            conn.execute(
                """
                INSERT INTO signal (
                    signal_id,
                    severity,
                    signal_type,
                    entity_type,
                    entity_id,
                    message
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    f"signal_{hashlib.sha256(reference.encode('utf-8')).hexdigest()[:16]}",
                    "medium",
                    "hmrc_vat_submission",
                    "filing",
                    obligation_id,
                    f"HMRC VAT submission recorded in {resolved_mode} mode by {submitted_by}.",
                ),
            )

    return {
        "submitted": True,
        "obligation_id": obligation_id,
        "submitted_at": submitted_at,
        "reference": reference,
        "mode": resolved_mode,
        "dry_run": False,
        "credential_state": credential_info,
    }
