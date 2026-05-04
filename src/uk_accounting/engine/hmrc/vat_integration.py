from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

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


def sync_hmrc_vat_obligations(db_path: str | Path, obligations: list[dict[str, str]] | None = None) -> dict[str, int]:
    rows = obligations or mock_vat_obligations()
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
                        item.get("source", "hmrc_mock"),
                    ),
                )
                synced += 1
    return {"obligations_synced": synced}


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
) -> dict[str, Any]:
    if not confirm:
        return {
            "submitted": False,
            "reason": "Submission blocked. Re-run with explicit confirm flag.",
        }

    submitted_at = _now_iso()
    reference = f"HMRC-{hashlib.sha256(f'{obligation_id}|{submitted_at}'.encode('utf-8')).hexdigest()[:10].upper()}"
    with connection(db_path) as conn:
        with conn:
            conn.execute(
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
                    f"Mock HMRC VAT submission recorded by {submitted_by}.",
                ),
            )

    return {
        "submitted": True,
        "obligation_id": obligation_id,
        "submitted_at": submitted_at,
        "reference": reference,
    }
