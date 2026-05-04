from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from uk_accounting.storage.sqlite import connection

DATE_FORMAT = "%Y-%m-%d"
HIGH_CONFIDENCE_THRESHOLD = 0.8
LOW_CONFIDENCE_THRESHOLD = 0.5
DEFAULT_DATE_WINDOW_DAYS = 3


@dataclass(slots=True)
class CandidateScore:
    transaction_id: str
    confidence: float
    reasons: list[str]


def _make_match_id(document_id: str, transaction_id: str) -> str:
    seed = f"{document_id}|{transaction_id}"
    return f"match_{hashlib.sha256(seed.encode('utf-8')).hexdigest()[:20]}"


def _safe_decimal(value: Any) -> Decimal | None:
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _safe_date(value: str | None) -> datetime.date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, DATE_FORMAT).date()
    except ValueError:
        return None


def _text_contains(source: str | None, needle: str | None) -> bool:
    if not source or not needle:
        return False
    return needle.strip().lower() in source.strip().lower()


def _score_candidate(
    transaction: dict[str, Any],
    document: dict[str, Any],
    *,
    date_window_days: int,
) -> CandidateScore:
    reasons: list[str] = []
    score = 0.0

    transaction_amount_minor = transaction.get("amount_minor")
    doc_amount = _safe_decimal(document.get("gross_amount")) or _safe_decimal(document.get("net_amount"))
    if doc_amount is not None and transaction_amount_minor is not None:
        doc_amount_minor = int((doc_amount * 100).to_integral_value())
        if doc_amount_minor == transaction_amount_minor:
            score += 0.55
            reasons.append("amount_exact")

    transaction_date = _safe_date(transaction.get("booking_date"))
    document_date = _safe_date(document.get("invoice_date"))
    if transaction_date and document_date:
        day_delta = abs((transaction_date - document_date).days)
        if day_delta == 0:
            score += 0.25
            reasons.append("date_exact")
        elif day_delta <= date_window_days:
            score += 0.15
            reasons.append("date_window")

    invoice_number = document.get("invoice_number")
    if _text_contains(transaction.get("reference"), invoice_number) or _text_contains(
        transaction.get("description"),
        invoice_number,
    ):
        score += 0.15
        reasons.append("reference_match")

    supplier = document.get("supplier_name")
    if _text_contains(transaction.get("counterparty_name"), supplier) or _text_contains(
        transaction.get("description"),
        supplier,
    ):
        score += 0.10
        reasons.append("counterparty_match")

    return CandidateScore(
        transaction_id=transaction["transaction_id"],
        confidence=min(score, 1.0),
        reasons=reasons,
    )


def _load_transactions(db_path: str | Path) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                transaction_id,
                booking_date,
                amount_minor,
                counterparty_name,
                reference,
                description
            FROM normalized_transaction
            WHERE status = 'active'
            ORDER BY booking_date ASC, transaction_id ASC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def _load_documents(db_path: str | Path) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                d.document_id,
                d.source_path,
                d.source_hash,
                e.invoice_number,
                e.invoice_date,
                e.supplier_name,
                e.net_amount,
                e.gross_amount
            FROM document d
            LEFT JOIN document_extraction e ON e.document_id = d.document_id
            WHERE d.status = 'active'
            ORDER BY d.document_id ASC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def _reset_automated_results(db_path: str | Path) -> None:
    with connection(db_path) as conn:
        with conn:
            conn.execute("DELETE FROM match_result WHERE manual_override = 0")


def _store_result(
    db_path: str | Path,
    *,
    document_id: str,
    transaction_id: str,
    confidence: float,
    status: str,
    reason_codes: list[str],
    review_required: bool,
) -> None:
    with connection(db_path) as conn:
        with conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO match_result (
                    match_id,
                    transaction_id,
                    document_id,
                    match_type,
                    confidence,
                    status,
                    reason_codes_json,
                    review_required,
                    manual_override
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    _make_match_id(document_id, transaction_id),
                    transaction_id,
                    document_id,
                    "one_to_one",
                    confidence,
                    status,
                    json.dumps(reason_codes),
                    int(review_required),
                ),
            )


def run_matching_pipeline(
    db_path: str | Path,
    *,
    high_confidence_threshold: float = HIGH_CONFIDENCE_THRESHOLD,
    low_confidence_threshold: float = LOW_CONFIDENCE_THRESHOLD,
    date_window_days: int = DEFAULT_DATE_WINDOW_DAYS,
) -> dict[str, int]:
    transactions = _load_transactions(db_path)
    documents = _load_documents(db_path)
    _reset_automated_results(db_path)

    matched = 0
    suggested = 0
    unresolved = 0

    matched_transactions: set[str] = set()
    for document in documents:
        candidates = [
            _score_candidate(tx, document, date_window_days=date_window_days)
            for tx in transactions
        ]
        candidates = [candidate for candidate in candidates if candidate.confidence > 0.0]
        if not candidates:
            continue

        candidates.sort(key=lambda item: item.confidence, reverse=True)
        best = candidates[0]
        second = candidates[1] if len(candidates) > 1 else None

        reason_codes = list(best.reasons)
        status = "unresolved"
        review_required = True

        near_tie = second is not None and abs(best.confidence - second.confidence) < 0.05
        if near_tie:
            reason_codes.append("duplicate_candidates")
            unresolved += 1
        elif best.confidence >= high_confidence_threshold and best.transaction_id not in matched_transactions:
            status = "matched"
            review_required = False
            matched += 1
            matched_transactions.add(best.transaction_id)
        elif best.confidence >= low_confidence_threshold:
            status = "suggested"
            suggested += 1
        else:
            reason_codes.append("low_confidence")
            unresolved += 1

        _store_result(
            db_path,
            document_id=document["document_id"],
            transaction_id=best.transaction_id,
            confidence=best.confidence,
            status=status,
            reason_codes=reason_codes,
            review_required=review_required,
        )

    return {
        "documents_scored": len(documents),
        "transactions_scored": len(transactions),
        "matched": matched,
        "suggested": suggested,
        "unresolved": unresolved,
    }


def list_unmatched_transactions(db_path: str | Path) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                t.transaction_id,
                t.booking_date,
                t.amount_minor,
                t.currency,
                t.counterparty_name,
                t.reference,
                t.description,
                t.period_key,
                t.status
            FROM normalized_transaction t
            LEFT JOIN match_result m
                ON m.transaction_id = t.transaction_id
               AND m.status = 'matched'
            WHERE t.status = 'active'
              AND m.match_id IS NULL
            ORDER BY t.booking_date ASC, t.transaction_id ASC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def list_unmatched_documents(db_path: str | Path) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                d.document_id,
                d.source_path,
                d.source_hash,
                d.original_filename,
                d.media_type,
                d.imported_at
            FROM document d
            LEFT JOIN match_result m
                ON m.document_id = d.document_id
               AND m.status = 'matched'
            WHERE d.status = 'active'
              AND m.match_id IS NULL
            ORDER BY d.document_id ASC
            """
        ).fetchall()
    return [dict(row) for row in rows]
