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
from uk_accounting.engine.integrations.observability import (
    execute_with_retry,
    fetch_idempotency_result,
    log_integration_run_event,
    make_idempotency_key,
    store_idempotency_result,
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
    idempotency_key = make_idempotency_key("hmrc", "vat_sync", resolved_mode)
    credential_info: dict[str, str] = {}
    if resolved_mode in {"sandbox", "live"}:
        credential_info = require_credentials(provider="hmrc", mode=resolved_mode, environ=environment)

    if obligations is not None:
        rows = obligations
        retry_attempts = 1
        backoff_schedule: list[float] = []
    elif resolved_mode == "mock":
        rows = mock_vat_obligations()
        retry_attempts = 1
        backoff_schedule = []
    elif resolved_mode == "sandbox":
        client = sandbox_client or StaticHMRCSandboxClient()
        retry_outcome = execute_with_retry(
            lambda: client.fetch_vat_obligations(HMRCSandboxFetchRequest()),
            max_attempts=3,
        )
        retry_attempts = retry_outcome.attempts
        backoff_schedule = retry_outcome.backoff_seconds
        if not retry_outcome.success:
            run_event_id = log_integration_run_event(
                db_path,
                provider="hmrc",
                operation="vat_sync",
                mode=resolved_mode,
                status="failed",
                attempts=retry_attempts,
                max_attempts=3,
                backoff_seconds=backoff_schedule,
                idempotency_key=idempotency_key,
                failure_classification=retry_outcome.failure_classification,
                message="Sandbox sync failed in adapter path.",
            )
            return {
                "obligations_synced": 0,
                "mode": resolved_mode,
                "credential_state": credential_info,
                "idempotency_key": idempotency_key,
                "run_event_id": run_event_id,
                "failure_classification": retry_outcome.failure_classification,
            }
        rows = retry_outcome.result
    else:
        if environment.get("UK_ACCOUNTING_HMRC_ALLOW_LIVE_SYNC") != "1":
            run_event_id = log_integration_run_event(
                db_path,
                provider="hmrc",
                operation="vat_sync",
                mode=resolved_mode,
                status="blocked",
                attempts=1,
                max_attempts=1,
                backoff_seconds=[],
                idempotency_key=idempotency_key,
                failure_classification="gate_blocked",
                message="Live HMRC sync gate blocked.",
            )
            return {
                "obligations_synced": 0,
                "mode": resolved_mode,
                "credential_state": credential_info,
                "disabled": True,
                "reason": "Live HMRC sync is gated. Set UK_ACCOUNTING_HMRC_ALLOW_LIVE_SYNC=1 to allow.",
                "idempotency_key": idempotency_key,
                "run_event_id": run_event_id,
            }
        rows = mock_sandbox_vat_obligations()
        retry_attempts = 1
        backoff_schedule = []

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
    payload = {
        "obligations_synced": synced,
        "mode": resolved_mode,
        "credential_state": credential_info,
        "idempotency_key": idempotency_key,
        "retry_attempts": retry_attempts,
        "retry_backoff_seconds": backoff_schedule,
    }
    run_event_id = log_integration_run_event(
        db_path,
        provider="hmrc",
        operation="vat_sync",
        mode=resolved_mode,
        status="success",
        attempts=retry_attempts,
        max_attempts=3 if resolved_mode == "sandbox" else 1,
        backoff_seconds=backoff_schedule,
        idempotency_key=idempotency_key,
        message="HMRC VAT sync completed.",
        metadata={"obligations_synced": synced},
    )
    payload["run_event_id"] = run_event_id
    store_idempotency_result(
        db_path,
        idempotency_key=idempotency_key,
        provider="hmrc",
        operation="vat_sync",
        mode=resolved_mode,
        status="success",
        result=payload,
    )
    return payload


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
    idempotency_key = make_idempotency_key("hmrc", "vat_submit", resolved_mode, obligation_id)
    credential_info: dict[str, str] = {}
    if resolved_mode in {"sandbox", "live"}:
        credential_info = require_credentials(provider="hmrc", mode=resolved_mode, environ=environment)

    existing = fetch_idempotency_result(db_path, idempotency_key)
    if existing and existing.get("status") == "success":
        run_event_id = log_integration_run_event(
            db_path,
            provider="hmrc",
            operation="vat_submit",
            mode=resolved_mode,
            status="blocked",
            attempts=1,
            max_attempts=1,
            backoff_seconds=[],
            idempotency_key=idempotency_key,
            failure_classification="duplicate_blocked",
            message="Duplicate submission prevented by idempotency key.",
        )
        return {
            "submitted": False,
            "dry_run": False,
            "reason": "Duplicate submission prevented by idempotency safeguard.",
            "mode": resolved_mode,
            "credential_state": credential_info,
            "idempotency_key": idempotency_key,
            "run_event_id": run_event_id,
        }

    if not confirm:
        run_event_id = log_integration_run_event(
            db_path,
            provider="hmrc",
            operation="vat_submit",
            mode=resolved_mode,
            status="blocked",
            attempts=1,
            max_attempts=1,
            backoff_seconds=[],
            idempotency_key=idempotency_key,
            failure_classification="confirmation_required",
            message="HMRC submit blocked until confirm flag is set.",
        )
        return {
            "submitted": False,
            "reason": "Submission blocked. Re-run with explicit confirm flag.",
            "mode": resolved_mode,
            "dry_run": False,
            "credential_state": credential_info,
            "idempotency_key": idempotency_key,
            "run_event_id": run_event_id,
        }

    if resolved_mode in {"sandbox", "live"} and not execute_submission:
        run_event_id = log_integration_run_event(
            db_path,
            provider="hmrc",
            operation="vat_submit",
            mode=resolved_mode,
            status="blocked",
            attempts=1,
            max_attempts=1,
            backoff_seconds=[],
            idempotency_key=idempotency_key,
            failure_classification="dry_run_only",
            message="HMRC submit remained in dry-run mode.",
        )
        return {
            "submitted": False,
            "dry_run": True,
            "reason": "Dry-run only. Re-run with --execute-submission for submission workflow.",
            "mode": resolved_mode,
            "credential_state": credential_info,
            "idempotency_key": idempotency_key,
            "run_event_id": run_event_id,
        }

    if resolved_mode == "live" and environment.get("UK_ACCOUNTING_HMRC_ALLOW_LIVE_SUBMISSION") != "1":
        run_event_id = log_integration_run_event(
            db_path,
            provider="hmrc",
            operation="vat_submit",
            mode=resolved_mode,
            status="blocked",
            attempts=1,
            max_attempts=1,
            backoff_seconds=[],
            idempotency_key=idempotency_key,
            failure_classification="gate_blocked",
            message="HMRC live submission gate blocked.",
        )
        return {
            "submitted": False,
            "dry_run": False,
            "reason": "Live submission gate blocked. Set UK_ACCOUNTING_HMRC_ALLOW_LIVE_SUBMISSION=1 to allow.",
            "mode": resolved_mode,
            "credential_state": credential_info,
            "idempotency_key": idempotency_key,
            "run_event_id": run_event_id,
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
                run_event_id = log_integration_run_event(
                    db_path,
                    provider="hmrc",
                    operation="vat_submit",
                    mode=resolved_mode,
                    status="failed",
                    attempts=1,
                    max_attempts=1,
                    backoff_seconds=[],
                    idempotency_key=idempotency_key,
                    failure_classification="not_found",
                    message="HMRC obligation not found for submission.",
                )
                return {
                    "submitted": False,
                    "dry_run": False,
                    "reason": f"Obligation not found: {obligation_id}",
                    "mode": resolved_mode,
                    "credential_state": credential_info,
                    "idempotency_key": idempotency_key,
                    "run_event_id": run_event_id,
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

    payload = {
        "submitted": True,
        "obligation_id": obligation_id,
        "submitted_at": submitted_at,
        "reference": reference,
        "mode": resolved_mode,
        "dry_run": False,
        "credential_state": credential_info,
        "idempotency_key": idempotency_key,
    }
    run_event_id = log_integration_run_event(
        db_path,
        provider="hmrc",
        operation="vat_submit",
        mode=resolved_mode,
        status="success",
        attempts=1,
        max_attempts=1,
        backoff_seconds=[],
        idempotency_key=idempotency_key,
        message="HMRC VAT submission completed.",
        metadata={"obligation_id": obligation_id},
    )
    payload["run_event_id"] = run_event_id
    store_idempotency_result(
        db_path,
        idempotency_key=idempotency_key,
        provider="hmrc",
        operation="vat_submit",
        mode=resolved_mode,
        status="success",
        result=payload,
    )
    return payload
