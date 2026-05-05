from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable

from uk_accounting.engine.integrations.readiness import IntegrationConfigError
from uk_accounting.storage.sqlite import connection

RETRY_BACKOFF_SECONDS = [0.0, 0.1, 0.2]


@dataclass(slots=True)
class RetryOutcome:
    attempts: int
    backoff_seconds: list[float]
    success: bool
    failure_classification: str | None
    failure_message: str | None
    result: Any


def _now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def classify_failure(exc: Exception) -> str:
    if isinstance(exc, IntegrationConfigError):
        return "configuration_error"
    if isinstance(exc, TimeoutError):
        return "timeout_error"
    if isinstance(exc, RuntimeError):
        return "adapter_error"
    if isinstance(exc, ValueError):
        return "validation_error"
    return "unknown_error"


def execute_with_retry(
    operation: Callable[[], Any],
    *,
    max_attempts: int = 3,
    backoff_seconds: list[float] | None = None,
) -> RetryOutcome:
    schedule = list(backoff_seconds or RETRY_BACKOFF_SECONDS)
    attempts = 0
    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        attempts = attempt
        try:
            result = operation()
            return RetryOutcome(
                attempts=attempts,
                backoff_seconds=schedule[: max(0, attempts - 1)],
                success=True,
                failure_classification=None,
                failure_message=None,
                result=result,
            )
        except Exception as exc:  # pragma: no cover - exercised by targeted failure tests
            last_error = exc
            if attempt >= max_attempts:
                break
    assert last_error is not None
    return RetryOutcome(
        attempts=attempts,
        backoff_seconds=schedule[: max(0, attempts - 1)],
        success=False,
        failure_classification=classify_failure(last_error),
        failure_message=str(last_error),
        result=None,
    )


def make_idempotency_key(provider: str, operation: str, mode: str, entity_id: str | None = None) -> str:
    seed = f"{provider}|{operation}|{mode}|{entity_id or ''}"
    return f"idem_{hashlib.sha256(seed.encode('utf-8')).hexdigest()[:24]}"


def fetch_idempotency_result(db_path: str | Path, idempotency_key: str) -> dict[str, Any] | None:
    with connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT idempotency_key, provider, operation, mode, status, result_json
            FROM integration_idempotency
            WHERE idempotency_key = ?
            LIMIT 1
            """,
            (idempotency_key,),
        ).fetchone()
    if not row:
        return None
    payload = dict(row)
    payload["result"] = json.loads(payload.pop("result_json")) if payload.get("result_json") else None
    return payload


def store_idempotency_result(
    db_path: str | Path,
    *,
    idempotency_key: str,
    provider: str,
    operation: str,
    mode: str,
    status: str,
    result: dict[str, Any],
) -> None:
    now_iso = _now_iso()
    with connection(db_path) as conn:
        with conn:
            conn.execute(
                """
                INSERT INTO integration_idempotency (
                    idempotency_key,
                    provider,
                    operation,
                    mode,
                    status,
                    result_json,
                    first_seen_at,
                    last_seen_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(idempotency_key) DO UPDATE SET
                    status = excluded.status,
                    result_json = excluded.result_json,
                    last_seen_at = excluded.last_seen_at
                """,
                (
                    idempotency_key,
                    provider,
                    operation,
                    mode,
                    status,
                    json.dumps(result, ensure_ascii=False),
                    now_iso,
                    now_iso,
                ),
            )


def log_integration_run_event(
    db_path: str | Path,
    *,
    provider: str,
    operation: str,
    mode: str,
    status: str,
    attempts: int,
    max_attempts: int,
    backoff_seconds: list[float],
    idempotency_key: str | None = None,
    failure_classification: str | None = None,
    message: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> str:
    started_at = _now_iso()
    finished_at = _now_iso()
    seed = f"{provider}|{operation}|{mode}|{started_at}|{attempts}|{status}"
    run_event_id = f"int_run_{hashlib.sha256(seed.encode('utf-8')).hexdigest()[:20]}"
    with connection(db_path) as conn:
        with conn:
            conn.execute(
                """
                INSERT INTO integration_run_event (
                    run_event_id,
                    provider,
                    operation,
                    mode,
                    status,
                    started_at,
                    finished_at,
                    attempt_count,
                    max_attempts,
                    backoff_schedule_json,
                    failure_classification,
                    message,
                    idempotency_key,
                    metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_event_id,
                    provider,
                    operation,
                    mode,
                    status,
                    started_at,
                    finished_at,
                    attempts,
                    max_attempts,
                    json.dumps(backoff_seconds),
                    failure_classification,
                    message,
                    idempotency_key,
                    json.dumps(metadata or {}, ensure_ascii=False),
                ),
            )
    return run_event_id


def integration_health_summary(db_path: str | Path) -> dict[str, Any]:
    with connection(db_path) as conn:
        by_provider = conn.execute(
            """
            SELECT provider, status, COUNT(*) AS count
            FROM integration_run_event
            GROUP BY provider, status
            ORDER BY provider ASC, status ASC
            """
        ).fetchall()
        recent_failures = conn.execute(
            """
            SELECT provider, operation, mode, failure_classification, message, finished_at
            FROM integration_run_event
            WHERE status = 'failed'
            ORDER BY finished_at DESC
            LIMIT 20
            """
        ).fetchall()

    return {
        "status_counts": [dict(row) for row in by_provider],
        "recent_failures": [dict(row) for row in recent_failures],
    }
