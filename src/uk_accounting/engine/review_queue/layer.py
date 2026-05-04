from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from uk_accounting.engine.matching.pipeline import list_unmatched_documents, list_unmatched_transactions
from uk_accounting.storage.sqlite import connection

VALID_REVIEW_STATUSES = {"open", "in_progress", "resolved", "dismissed"}


def _now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _case_id(entity_type: str, entity_id: str, issue_type: str) -> str:
    digest = hashlib.sha256(f"{entity_type}|{entity_id}|{issue_type}".encode("utf-8")).hexdigest()[:20]
    return f"review_{digest}"


def _upsert_review_case(
    db_path: str | Path,
    *,
    entity_type: str,
    entity_id: str,
    severity: str,
    issue_type: str,
    title: str,
    description: str,
    suggested_action: str,
) -> None:
    review_case_id = _case_id(entity_type, entity_id, issue_type)
    created_at = _now_iso()
    with connection(db_path) as conn:
        with conn:
            conn.execute(
                """
                INSERT INTO review_case (
                    review_case_id,
                    entity_type,
                    entity_id,
                    severity,
                    issue_type,
                    title,
                    description,
                    suggested_action,
                    created_at,
                    status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'open')
                ON CONFLICT(review_case_id) DO UPDATE SET
                    severity = excluded.severity,
                    title = excluded.title,
                    description = excluded.description,
                    suggested_action = excluded.suggested_action
                """,
                (
                    review_case_id,
                    entity_type,
                    entity_id,
                    severity,
                    issue_type,
                    title,
                    description,
                    suggested_action,
                    created_at,
                ),
            )


def refresh_review_queue(db_path: str | Path) -> dict[str, int]:
    created_or_updated = 0

    unmatched_transactions = list_unmatched_transactions(db_path)
    for row in unmatched_transactions:
        _upsert_review_case(
            db_path,
            entity_type="transaction",
            entity_id=row["transaction_id"],
            severity="medium",
            issue_type="unmatched_transaction",
            title="Transaction has no matched document",
            description="No matched document is linked to this transaction.",
            suggested_action="Attach or reconcile a supporting document.",
        )
        created_or_updated += 1

    unmatched_documents = list_unmatched_documents(db_path)
    for row in unmatched_documents:
        _upsert_review_case(
            db_path,
            entity_type="document",
            entity_id=row["document_id"],
            severity="medium",
            issue_type="unmatched_document",
            title="Document has no matched transaction",
            description="No matched transaction is linked to this document.",
            suggested_action="Find or import the corresponding transaction and rerun matching.",
        )
        created_or_updated += 1

    with connection(db_path) as conn:
        unresolved_matches = conn.execute(
            """
            SELECT match_id, status, confidence
            FROM match_result
            WHERE status IN ('suggested', 'unresolved')
            """
        ).fetchall()
        ledger_review = conn.execute(
            """
            SELECT ledger_entry_id, category, vat_treatment
            FROM ledger_entry
            WHERE review_status = 'required'
            """
        ).fetchall()

    for row in unresolved_matches:
        _upsert_review_case(
            db_path,
            entity_type="match",
            entity_id=row["match_id"],
            severity="high" if row["status"] == "unresolved" else "medium",
            issue_type="unresolved_match",
            title="Match result requires review",
            description=f"Match status is {row['status']} with confidence {row['confidence']}.",
            suggested_action="Review candidate links and confirm or reject the match.",
        )
        created_or_updated += 1

    for row in ledger_review:
        _upsert_review_case(
            db_path,
            entity_type="vat_entry",
            entity_id=row["ledger_entry_id"],
            severity="high",
            issue_type="vat_review_required",
            title="VAT treatment requires review",
            description=f"Ledger category '{row['category']}' has VAT treatment '{row['vat_treatment']}' pending review.",
            suggested_action="Resolve category/VAT treatment and mark review complete.",
        )
        created_or_updated += 1

    return {"cases_touched": created_or_updated}


def list_review_cases(db_path: str | Path, status: str | None = None) -> list[dict[str, Any]]:
    query = """
        SELECT
            review_case_id,
            entity_type,
            entity_id,
            severity,
            issue_type,
            title,
            description,
            suggested_action,
            created_at,
            status,
            owner,
            resolution_notes,
            resolved_at
        FROM review_case
    """
    params: list[Any] = []
    if status:
        query += " WHERE status = ?"
        params.append(status)
    query += " ORDER BY created_at ASC, review_case_id ASC"

    with connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def update_review_case_status(
    db_path: str | Path,
    *,
    review_case_id: str,
    status: str,
    owner: str | None = None,
    resolution_notes: str | None = None,
) -> None:
    if status not in VALID_REVIEW_STATUSES:
        raise ValueError(f"Invalid review status '{status}'. Expected one of: {', '.join(sorted(VALID_REVIEW_STATUSES))}.")

    resolved_at = _now_iso() if status in {"resolved", "dismissed"} else None
    with connection(db_path) as conn:
        with conn:
            conn.execute(
                """
                UPDATE review_case
                SET
                    status = ?,
                    owner = COALESCE(?, owner),
                    resolution_notes = COALESCE(?, resolution_notes),
                    resolved_at = ?
                WHERE review_case_id = ?
                """,
                (status, owner, resolution_notes, resolved_at, review_case_id),
            )


def log_override(
    db_path: str | Path,
    *,
    entity_type: str,
    entity_id: str,
    field_name: str,
    old_value: str | None,
    new_value: str | None,
    changed_by: str,
    reason: str | None = None,
) -> str:
    override_id = f"override_{hashlib.sha256(f'{entity_type}|{entity_id}|{field_name}|{_now_iso()}'.encode('utf-8')).hexdigest()[:20]}"
    changed_at = _now_iso()

    with connection(db_path) as conn:
        with conn:
            conn.execute(
                """
                INSERT INTO override_log (
                    override_id,
                    entity_type,
                    entity_id,
                    field_name,
                    old_value,
                    new_value,
                    changed_by,
                    reason,
                    changed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    override_id,
                    entity_type,
                    entity_id,
                    field_name,
                    old_value,
                    new_value,
                    changed_by,
                    reason,
                    changed_at,
                ),
            )
    return override_id
