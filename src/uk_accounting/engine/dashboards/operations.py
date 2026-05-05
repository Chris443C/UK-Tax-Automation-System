from __future__ import annotations

from pathlib import Path
from typing import Any

from uk_accounting.engine.integrations.observability import integration_health_summary
from uk_accounting.engine.matching.pipeline import list_unmatched_documents, list_unmatched_transactions
from uk_accounting.engine.review_queue.layer import list_review_cases
from uk_accounting.storage.sqlite import connection


def unresolved_work_dashboard(db_path: str | Path) -> dict[str, Any]:
    unmatched_transactions = list_unmatched_transactions(db_path)
    unmatched_documents = list_unmatched_documents(db_path)
    open_cases = list_review_cases(db_path, status="open")
    in_progress_cases = list_review_cases(db_path, status="in_progress")

    with connection(db_path) as conn:
        unresolved_matches = conn.execute(
            "SELECT COUNT(*) AS count FROM match_result WHERE status IN ('suggested', 'unresolved')"
        ).fetchone()["count"]

    return {
        "open_review_cases": len(open_cases),
        "in_progress_review_cases": len(in_progress_cases),
        "unmatched_transactions": len(unmatched_transactions),
        "unmatched_documents": len(unmatched_documents),
        "unresolved_matches": unresolved_matches,
    }


def filing_status_dashboard(db_path: str | Path) -> dict[str, Any]:
    with connection(db_path) as conn:
        by_status = conn.execute(
            """
            SELECT status, COUNT(*) AS count
            FROM filing_obligation
            GROUP BY status
            ORDER BY status ASC
            """
        ).fetchall()
        due_soon = conn.execute(
            """
            SELECT obligation_id, obligation_type, period_key, due_date, status
            FROM filing_obligation
            WHERE status IN ('open', 'due_soon', 'overdue')
            ORDER BY due_date ASC
            LIMIT 20
            """
        ).fetchall()

    return {
        "status_counts": [dict(row) for row in by_status],
        "due_obligations": [dict(row) for row in due_soon],
    }


def export_browser(output_dir: str | Path) -> list[dict[str, Any]]:
    path = Path(output_dir).resolve()
    if not path.exists():
        return []
    files = []
    for file_path in sorted(path.rglob("*")):
        if file_path.is_file():
            stats = file_path.stat()
            files.append(
                {
                    "path": str(file_path),
                    "size_bytes": stats.st_size,
                    "modified_at_epoch": int(stats.st_mtime),
                }
            )
    return files


def integration_health_dashboard(db_path: str | Path) -> dict[str, Any]:
    return integration_health_summary(db_path)
