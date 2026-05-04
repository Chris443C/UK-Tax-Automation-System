from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from uk_accounting.storage.sqlite import connection


def enable_sole_trader_mode(
    workspace: str | Path,
    *,
    legal_name: str,
    trading_name: str | None = None,
    utr: str | None = None,
    national_insurance_number: str | None = None,
) -> dict[str, Any]:
    workspace_path = Path(workspace).resolve()
    entity_path = workspace_path / "00-entity" / "entity.json"
    entity_path.parent.mkdir(parents=True, exist_ok=True)

    if entity_path.exists():
        payload = json.loads(entity_path.read_text(encoding="utf-8"))
    else:
        payload = {"entity": {}}

    payload.setdefault("entity", {})
    payload["entity"]["legal_name"] = legal_name
    payload["entity"]["trading_name"] = trading_name or legal_name
    payload["entity"]["utr"] = utr or payload["entity"].get("utr", "")
    payload["entity"]["national_insurance_number"] = national_insurance_number or payload["entity"].get("national_insurance_number", "")
    payload["entity"]["entity_type"] = "sole_trader"
    payload["entity"]["mtd_it_mode"] = True

    payload["mtd_it_ruleset"] = {
        "income_categories": ["sales_income", "other_income"],
        "expense_categories": ["allowable_business_expense", "capital"],
        "review_required_on_unknown": True,
    }

    entity_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return {"entity_path": str(entity_path), "entity_type": "sole_trader"}


def _mtd_quarter_key(date_value: datetime.date) -> str:
    month = date_value.month
    year = date_value.year
    # UK tax year quarters starting April
    if month in (4, 5, 6):
        return f"{year}-Q1"
    if month in (7, 8, 9):
        return f"{year}-Q2"
    if month in (10, 11, 12):
        return f"{year}-Q3"
    return f"{year}-Q4"


def prepare_mtd_it_updates(
    db_path: str | Path,
    output_dir: str | Path,
    *,
    tax_year_start: int,
) -> dict[str, str]:
    with connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT booking_date, amount_minor, direction, status
            FROM normalized_transaction
            WHERE status = 'active'
            ORDER BY booking_date ASC
            """
        ).fetchall()

    quarterly: dict[str, dict[str, int]] = defaultdict(lambda: {"inflow_minor": 0, "outflow_minor": 0, "net_minor": 0})
    annual = {"inflow_minor": 0, "outflow_minor": 0, "net_minor": 0}

    for row in rows:
        booking_date = datetime.strptime(row["booking_date"], "%Y-%m-%d").date()
        amount_minor = int(row["amount_minor"])
        quarter_key = _mtd_quarter_key(booking_date)
        if amount_minor >= 0:
            quarterly[quarter_key]["inflow_minor"] += amount_minor
            annual["inflow_minor"] += amount_minor
        else:
            quarterly[quarter_key]["outflow_minor"] += amount_minor
            annual["outflow_minor"] += amount_minor
        quarterly[quarter_key]["net_minor"] += amount_minor
        annual["net_minor"] += amount_minor

    output_root = Path(output_dir).resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    quarterly_path = output_root / f"mtd_it_quarterly_{tax_year_start}.json"
    annual_path = output_root / f"mtd_it_annual_{tax_year_start}.json"

    quarterly_payload = {
        "tax_year_start": tax_year_start,
        "quarters": dict(sorted(quarterly.items())),
    }
    annual_payload = {
        "tax_year_start": tax_year_start,
        "annual_summary": annual,
    }

    quarterly_path.write_text(json.dumps(quarterly_payload, indent=2) + "\n", encoding="utf-8")
    annual_path.write_text(json.dumps(annual_payload, indent=2) + "\n", encoding="utf-8")

    return {
        "quarterly_update": str(quarterly_path),
        "annual_update": str(annual_path),
    }
