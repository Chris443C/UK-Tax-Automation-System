from __future__ import annotations

import json
import os
from collections.abc import Mapping
from pathlib import Path
from statistics import median
from typing import Any

from uk_accounting.engine.integrations.observability import (
    execute_with_retry,
    log_integration_run_event,
    make_idempotency_key,
    store_idempotency_result,
)
from uk_accounting.engine.integrations.readiness import require_credentials, resolve_integration_mode
from uk_accounting.engine.open_banking.sandbox_connector import (
    OpenBankingHandshakeRequest,
    OpenBankingSandboxConnector,
    StaticOpenBankingSandboxConnector,
    import_sandbox_transactions,
)
from uk_accounting.storage.sqlite import connection


def mock_open_banking_transactions() -> list[dict[str, Any]]:
    return [
        {
            "transaction_id": "ob-mock-001",
            "booking_date": "2026-04-01",
            "amount_minor": -5025,
            "currency": "GBP",
            "description": "Amazon purchase",
            "counterparty_name": "Amazon",
            "reference": "AMZ123",
        },
        {
            "transaction_id": "ob-mock-002",
            "booking_date": "2026-04-02",
            "amount_minor": 120000,
            "currency": "GBP",
            "description": "Client payment",
            "counterparty_name": "Client Ltd",
            "reference": "INV001",
        },
    ]


def open_banking_connector_status(
    *,
    mode: str | None = None,
    environ: Mapping[str, str] | None = None,
    sandbox_connector: OpenBankingSandboxConnector | None = None,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    resolved_mode = resolve_integration_mode(
        env_var="UK_ACCOUNTING_OPEN_BANKING_MODE",
        explicit_mode=mode,
        default_mode="mock",
    )
    environment = environ or os.environ

    if resolved_mode == "mock":
        connector = sandbox_connector or StaticOpenBankingSandboxConnector()
        retry_outcome = execute_with_retry(
            lambda: connector.handshake_status(OpenBankingHandshakeRequest(provider="open_banking_mock")),
            max_attempts=3,
        )
        if not retry_outcome.success:
            raise RuntimeError("Open Banking mock handshake failed.")
        handshake = retry_outcome.result
        return [
            {
                "provider": "open_banking_sandbox_adapter",
                "status": handshake["status"],
                "mode": "mock",
                "handshake": handshake["handshake"],
                "transaction_fixture_count": len(mock_open_banking_transactions()),
            },
            {"provider": "manual_import", "status": "active", "mode": "local"},
        ]

    credentials = require_credentials(provider="open_banking", mode=resolved_mode, environ=environment)
    connector = sandbox_connector or StaticOpenBankingSandboxConnector()
    retry_outcome = execute_with_retry(
        lambda: connector.handshake_status(OpenBankingHandshakeRequest(provider=f"open_banking_{resolved_mode}")),
        max_attempts=3,
    )
    if not retry_outcome.success:
        if db_path is not None:
            log_integration_run_event(
                db_path,
                provider="open_banking",
                operation="status_handshake",
                mode=resolved_mode,
                status="failed",
                attempts=retry_outcome.attempts,
                max_attempts=3,
                backoff_seconds=retry_outcome.backoff_seconds,
                failure_classification=retry_outcome.failure_classification,
                message="Open Banking sandbox handshake failed.",
            )
        raise RuntimeError("Open Banking handshake failed.")
    handshake = retry_outcome.result
    if resolved_mode == "live" and environment.get("UK_ACCOUNTING_OPEN_BANKING_ALLOW_LIVE_CONNECT") != "1":
        if db_path is not None:
            log_integration_run_event(
                db_path,
                provider="open_banking",
                operation="status_handshake",
                mode=resolved_mode,
                status="blocked",
                attempts=1,
                max_attempts=1,
                backoff_seconds=[],
                failure_classification="gate_blocked",
                message="Open Banking live connect gate blocked.",
            )
        return [
            {
                "provider": "open_banking_live",
                "status": "disabled",
                "mode": "live",
                "handshake": "live_gate_blocked",
                "credential_state": credentials,
            },
            {"provider": "manual_import", "status": "active", "mode": "local"},
        ]

    return [
        {
            "provider": "open_banking_sandbox_adapter",
            "status": handshake["status"],
            "mode": resolved_mode,
            "handshake": handshake["handshake"],
            "credential_state": credentials,
            "transaction_fixture_count": len(mock_open_banking_transactions()),
        },
        {"provider": "manual_import", "status": "active", "mode": "local"},
    ]


def import_open_banking_transactions(
    db_path: str | Path,
    *,
    mode: str | None = None,
    environ: Mapping[str, str] | None = None,
    sandbox_connector: OpenBankingSandboxConnector | None = None,
) -> dict[str, Any]:
    resolved_mode = resolve_integration_mode(
        env_var="UK_ACCOUNTING_OPEN_BANKING_MODE",
        explicit_mode=mode,
        default_mode="mock",
    )
    environment = environ or os.environ
    idempotency_key = make_idempotency_key("open_banking", "sandbox_import", resolved_mode)
    credential_state: dict[str, str] = {}
    if resolved_mode in {"sandbox", "live"}:
        credential_state = require_credentials(provider="open_banking", mode=resolved_mode, environ=environment)

    if resolved_mode == "live" and environment.get("UK_ACCOUNTING_OPEN_BANKING_ALLOW_LIVE_IMPORT") != "1":
        run_event_id = log_integration_run_event(
            db_path,
            provider="open_banking",
            operation="sandbox_import",
            mode=resolved_mode,
            status="blocked",
            attempts=1,
            max_attempts=1,
            backoff_seconds=[],
            idempotency_key=idempotency_key,
            failure_classification="gate_blocked",
            message="Open Banking live import gate blocked.",
        )
        return {
            "mode": resolved_mode,
            "disabled": True,
            "reason": "Live Open Banking import is gated. Set UK_ACCOUNTING_OPEN_BANKING_ALLOW_LIVE_IMPORT=1 to allow.",
            "credential_state": credential_state,
            "records_received": 0,
            "raw_inserted": 0,
            "normalized_inserted": 0,
            "idempotency_key": idempotency_key,
            "run_event_id": run_event_id,
        }

    retry_outcome = execute_with_retry(
        lambda: import_sandbox_transactions(
            db_path,
            connector=sandbox_connector or StaticOpenBankingSandboxConnector(),
            source_account_id=f"open_banking_{resolved_mode}",
            source_account_type="bank_feed",
        ),
        max_attempts=3,
    )
    if not retry_outcome.success:
        run_event_id = log_integration_run_event(
            db_path,
            provider="open_banking",
            operation="sandbox_import",
            mode=resolved_mode,
            status="failed",
            attempts=retry_outcome.attempts,
            max_attempts=3,
            backoff_seconds=retry_outcome.backoff_seconds,
            idempotency_key=idempotency_key,
            failure_classification=retry_outcome.failure_classification,
            message="Open Banking sandbox import failed.",
        )
        return {
            "mode": resolved_mode,
            "credential_state": credential_state,
            "idempotency_key": idempotency_key,
            "run_event_id": run_event_id,
            "records_received": 0,
            "raw_inserted": 0,
            "normalized_inserted": 0,
            "failure_classification": retry_outcome.failure_classification,
        }

    result = retry_outcome.result
    payload = {
        **result,
        "mode": resolved_mode,
        "credential_state": credential_state,
        "idempotency_key": idempotency_key,
        "retry_attempts": retry_outcome.attempts,
        "retry_backoff_seconds": retry_outcome.backoff_seconds,
    }
    run_event_id = log_integration_run_event(
        db_path,
        provider="open_banking",
        operation="sandbox_import",
        mode=resolved_mode,
        status="success",
        attempts=retry_outcome.attempts,
        max_attempts=3,
        backoff_seconds=retry_outcome.backoff_seconds,
        idempotency_key=idempotency_key,
        message="Open Banking sandbox import completed.",
        metadata={"normalized_inserted": payload["normalized_inserted"]},
    )
    payload["run_event_id"] = run_event_id
    store_idempotency_result(
        db_path,
        idempotency_key=idempotency_key,
        provider="open_banking",
        operation="sandbox_import",
        mode=resolved_mode,
        status="success",
        result=payload,
    )
    return payload


def run_anomaly_scan(db_path: str | Path) -> dict[str, Any]:
    with connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT transaction_id, booking_date, amount_minor, description, counterparty_name
            FROM normalized_transaction
            WHERE status = 'active'
            ORDER BY booking_date ASC
            """
        ).fetchall()

    if not rows:
        return {"signals_created": 0, "signals": []}

    magnitudes = [abs(int(row["amount_minor"])) for row in rows]
    baseline = median(magnitudes) if magnitudes else 0
    threshold = max(1000, int(baseline * 3))

    signals: list[dict[str, Any]] = []
    with connection(db_path) as conn:
        with conn:
            for row in rows:
                amount_minor = int(row["amount_minor"])
                if abs(amount_minor) < threshold:
                    continue
                signal_id = f"signal_auto_{row['transaction_id']}"
                message = f"Amount {amount_minor} exceeds anomaly threshold {threshold}."
                conn.execute(
                    """
                    INSERT OR REPLACE INTO signal (
                        signal_id,
                        severity,
                        signal_type,
                        entity_type,
                        entity_id,
                        message
                    ) VALUES (?, 'high', 'anomaly_amount_outlier', 'transaction', ?, ?)
                    """,
                    (signal_id, row["transaction_id"], message),
                )
                signals.append(
                    {
                        "signal_id": signal_id,
                        "transaction_id": row["transaction_id"],
                        "amount_minor": amount_minor,
                        "threshold_minor": threshold,
                    }
                )

    return {"signals_created": len(signals), "signals": signals}


def suggest_reference_matches(db_path: str | Path) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT transaction_id, reference, description
            FROM normalized_transaction
            WHERE status = 'active'
            ORDER BY booking_date ASC, transaction_id ASC
            """
        ).fetchall()

    suggestions: list[dict[str, Any]] = []
    seen_descriptions: dict[str, str] = {}
    for row in rows:
        description = (row["description"] or "").strip().lower()
        reference = (row["reference"] or "").strip()
        if not description or not reference:
            continue
        if description in seen_descriptions and seen_descriptions[description] != reference:
            suggestions.append(
                {
                    "description": description,
                    "existing_reference": seen_descriptions[description],
                    "candidate_reference": reference,
                    "transaction_id": row["transaction_id"],
                }
            )
        else:
            seen_descriptions[description] = reference
    return suggestions


def generate_accountant_question_pack(db_path: str | Path, output_dir: str | Path) -> dict[str, str]:
    with connection(db_path) as conn:
        unresolved_cases = conn.execute(
            """
            SELECT review_case_id, issue_type, title, entity_type, entity_id
            FROM review_case
            WHERE status IN ('open', 'in_progress')
            ORDER BY created_at ASC
            """
        ).fetchall()

    questions = []
    for row in unresolved_cases:
        questions.append(
            {
                "question": f"Please review {row['issue_type']} for {row['entity_type']}:{row['entity_id']}.",
                "source_review_case_id": row["review_case_id"],
                "title": row["title"],
            }
        )

    output_root = Path(output_dir).resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    output_path = output_root / "accountant_questions.json"
    output_path.write_text(json.dumps({"questions": questions}, indent=2) + "\n", encoding="utf-8")

    return {"question_pack": str(output_path)}
