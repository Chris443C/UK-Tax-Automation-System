from __future__ import annotations

import csv
import hashlib
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from uk_accounting.storage.sqlite import connection


def _now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file_handle:
        for chunk in iter(lambda: file_handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _payroll_entry_id(source_file: str, index: int, employee: str, pay_date: str) -> str:
    seed = f"{source_file}|{index}|{employee}|{pay_date}"
    return f"pay_{hashlib.sha256(seed.encode('utf-8')).hexdigest()[:20]}"


def import_payroll_csv(csv_path: str | Path, db_path: str | Path) -> dict[str, int]:
    path = Path(csv_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"Payroll CSV not found: {path}")

    source_hash = _sha256_file(path)
    inserted = 0
    review_required = 0
    imported_at = _now_iso()

    with path.open("r", encoding="utf-8-sig", newline="") as file_handle:
        reader = csv.DictReader(file_handle)
        with connection(db_path) as conn:
            with conn:
                for index, row in enumerate(reader, start=1):
                    pay_date = row["pay_date"].strip()
                    employee_name = row["employee_name"].strip()
                    gross_pay = Decimal(row["gross_pay"])
                    paye_amount = Decimal(row["paye_amount"])
                    nic_amount = Decimal(row["nic_amount"])
                    net_pay = Decimal(row["net_pay"])
                    pay_period = row.get("pay_period", pay_date[:7]).strip() or pay_date[:7]
                    evidence_status = "sufficient"
                    if paye_amount <= Decimal("0") or nic_amount < Decimal("0"):
                        evidence_status = "partial"

                    payroll_entry_id = _payroll_entry_id(str(path), index, employee_name, pay_date)
                    before = conn.total_changes
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO payroll_entry (
                            payroll_entry_id,
                            pay_period,
                            pay_date,
                            employee_name,
                            gross_pay,
                            paye_amount,
                            nic_amount,
                            net_pay,
                            currency,
                            source_file,
                            source_hash,
                            imported_at,
                            evidence_status
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'GBP', ?, ?, ?, ?)
                        """,
                        (
                            payroll_entry_id,
                            pay_period,
                            pay_date,
                            employee_name,
                            str(gross_pay),
                            str(paye_amount),
                            str(nic_amount),
                            str(net_pay),
                            str(path),
                            source_hash,
                            imported_at,
                            evidence_status,
                        ),
                    )
                    if conn.total_changes > before:
                        inserted += 1
                        if evidence_status != "sufficient":
                            review_required += 1
                            conn.execute(
                                """
                                INSERT OR REPLACE INTO review_case (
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
                                ) VALUES (?, 'filing', ?, 'medium', 'payroll_evidence_partial', ?, ?, ?, ?, 'open')
                                """,
                                (
                                    f"review_{hashlib.sha256(payroll_entry_id.encode('utf-8')).hexdigest()[:20]}",
                                    payroll_entry_id,
                                    "Payroll evidence requires review",
                                    f"PAYE/NIC evidence is marked {evidence_status} for this payroll entry.",
                                    "Review payroll source evidence and confirm PAYE/NIC values.",
                                    imported_at,
                                ),
                            )

    return {"inserted": inserted, "review_required": review_required}


def ensure_fps_eps_reminders(db_path: str | Path, period_key: str) -> dict[str, int]:
    reminders_added = 0
    due_date = f"{period_key}-19"
    obligations = [
        (f"fps-{period_key}", "fps"),
        (f"eps-{period_key}", "eps"),
    ]
    with connection(db_path) as conn:
        with conn:
            for obligation_id, obligation_type in obligations:
                before = conn.total_changes
                conn.execute(
                    """
                    INSERT OR IGNORE INTO filing_obligation (
                        obligation_id,
                        obligation_type,
                        period_key,
                        due_date,
                        status,
                        source
                    ) VALUES (?, ?, ?, ?, 'open', 'payroll_engine')
                    """,
                    (obligation_id, obligation_type, period_key, due_date),
                )
                if conn.total_changes > before:
                    reminders_added += 1
    return {"reminders_added": reminders_added}


def payroll_review_summary(db_path: str | Path) -> dict[str, Any]:
    with connection(db_path) as conn:
        entry_count = conn.execute("SELECT COUNT(*) AS count FROM payroll_entry").fetchone()["count"]
        partial_count = conn.execute(
            "SELECT COUNT(*) AS count FROM payroll_entry WHERE evidence_status IN ('partial', 'missing')"
        ).fetchone()["count"]
        review_cases = conn.execute(
            "SELECT COUNT(*) AS count FROM review_case WHERE issue_type = 'payroll_evidence_partial' AND status IN ('open', 'in_progress')"
        ).fetchone()["count"]

    return {
        "payroll_entries": entry_count,
        "evidence_partial_or_missing": partial_count,
        "open_payroll_review_cases": review_cases,
    }
