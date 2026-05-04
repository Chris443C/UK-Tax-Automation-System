from __future__ import annotations

import hashlib
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

from uk_accounting.storage.sqlite import connection

TWENTY_PERCENT = Decimal("0.20")
ONE_HUNDRED_TWENTY_PERCENT = Decimal("1.20")


@dataclass(slots=True)
class CategorisationDecision:
    category: str
    category_source: str
    tax_treatment: str
    vat_treatment: str
    review_required: bool


@dataclass(slots=True)
class Rule:
    pattern: str
    category: str
    tax_treatment: str
    vat_treatment: str


DEFAULT_COUNTERPARTY_RULES = [
    Rule("hmrc", "tax_payment", "tax_payment", "outside_scope"),
    Rule("amazon", "office_supplies", "allowable_business_expense", "standard_input"),
    Rule("client", "sales_income", "sales_income", "standard_output"),
]

DEFAULT_KEYWORD_RULES = [
    Rule("software", "software", "allowable_business_expense", "standard_input"),
    Rule("subscription", "software", "allowable_business_expense", "standard_input"),
    Rule("fee", "bank_fees", "allowable_business_expense", "outside_scope"),
    Rule("invoice", "sales_income", "sales_income", "standard_output"),
]


def _contains(value: str | None, pattern: str) -> bool:
    if not value:
        return False
    return pattern.lower() in value.lower()


def _fallback_decision() -> CategorisationDecision:
    return CategorisationDecision(
        category="uncategorised",
        category_source="heuristic",
        tax_treatment="unknown",
        vat_treatment="mixed_review",
        review_required=True,
    )


def _tax_treatment_for_category(category: str) -> str:
    if category == "sales_income":
        return "sales_income"
    if category == "tax_payment":
        return "tax_payment"
    return "allowable_business_expense"


def _load_counterparty_rules_from_db(db_path: str | Path) -> list[Rule]:
    with connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                display_name,
                default_category,
                default_vat_treatment
            FROM counterparty
            WHERE auto_match_enabled = 1
              AND default_category IS NOT NULL
              AND default_vat_treatment IS NOT NULL
            ORDER BY display_name ASC
            """
        ).fetchall()
    rules: list[Rule] = []
    for row in rows:
        rules.append(
            Rule(
                pattern=row["display_name"],
                category=row["default_category"],
                tax_treatment=_tax_treatment_for_category(row["default_category"]),
                vat_treatment=row["default_vat_treatment"],
            )
        )
    return rules


def _categorise_transaction(transaction: dict[str, Any], counterparty_rules: list[Rule]) -> CategorisationDecision:
    counterparty_name = transaction.get("counterparty_name") or ""
    description = transaction.get("description") or ""
    reference = transaction.get("reference") or ""
    combined_text = f"{description} {reference}".strip()

    for rule in counterparty_rules:
        if _contains(counterparty_name, rule.pattern):
            return CategorisationDecision(
                category=rule.category,
                category_source="counterparty_rule",
                tax_treatment=rule.tax_treatment,
                vat_treatment=rule.vat_treatment,
                review_required=False,
            )

    for rule in DEFAULT_KEYWORD_RULES:
        if _contains(combined_text, rule.pattern):
            return CategorisationDecision(
                category=rule.category,
                category_source="keyword_rule",
                tax_treatment=rule.tax_treatment,
                vat_treatment=rule.vat_treatment,
                review_required=False,
            )

    return _fallback_decision()


def _to_decimal_amount(amount_minor: int) -> Decimal:
    return (Decimal(amount_minor) / Decimal("100")).quantize(Decimal("0.01"))


def _compute_vat_components(amount_minor: int, vat_treatment: str) -> tuple[Decimal, Decimal, Decimal, bool]:
    gross_amount = _to_decimal_amount(amount_minor)
    if vat_treatment in {"standard_input", "standard_output"}:
        net_amount = (gross_amount / ONE_HUNDRED_TWENTY_PERCENT).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        vat_amount = (gross_amount - net_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return net_amount, vat_amount, gross_amount, False

    if vat_treatment in {"zero_rated", "exempt", "outside_scope"}:
        return gross_amount, Decimal("0.00"), gross_amount, False

    return gross_amount, Decimal("0.00"), gross_amount, True


def _make_id(prefix: str, transaction_id: str) -> str:
    digest = hashlib.sha256(transaction_id.encode("utf-8")).hexdigest()[:16]
    return f"{prefix}_{digest}"


def run_categorisation_and_vat(db_path: str | Path) -> dict[str, int]:
    dynamic_counterparty_rules = _load_counterparty_rules_from_db(db_path)
    effective_counterparty_rules = dynamic_counterparty_rules + DEFAULT_COUNTERPARTY_RULES

    with connection(db_path) as conn:
        transactions = conn.execute(
            """
            SELECT
                transaction_id,
                amount_minor,
                counterparty_name,
                reference,
                description
            FROM normalized_transaction
            WHERE status = 'active'
            ORDER BY booking_date ASC, transaction_id ASC
            """
        ).fetchall()

        applied = 0
        review_required = 0

        with conn:
            conn.execute("DELETE FROM vat_entry")
            conn.execute("DELETE FROM ledger_entry")

            for tx_row in transactions:
                tx = dict(tx_row)
                decision = _categorise_transaction(tx, effective_counterparty_rules)
                ledger_entry_id = _make_id("ledger", tx["transaction_id"])
                vat_entry_id = _make_id("vat", tx["transaction_id"])

                conn.execute(
                    """
                    INSERT INTO ledger_entry (
                        ledger_entry_id,
                        transaction_id,
                        category,
                        category_source,
                        tax_treatment,
                        vat_treatment,
                        evidence_status,
                        review_status,
                        disallowable_flag,
                        capital_asset_flag,
                        payroll_flag,
                        director_loan_flag
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, 0)
                    """,
                    (
                        ledger_entry_id,
                        tx["transaction_id"],
                        decision.category,
                        decision.category_source,
                        decision.tax_treatment,
                        decision.vat_treatment,
                        "partial" if decision.review_required else "sufficient",
                        "required" if decision.review_required else "not_required",
                    ),
                )

                net_amount, vat_amount, gross_amount, vat_review_required = _compute_vat_components(
                    tx["amount_minor"],
                    decision.vat_treatment,
                )
                requires_review = decision.review_required or vat_review_required
                conn.execute(
                    """
                    INSERT INTO vat_entry (
                        vat_entry_id,
                        ledger_entry_id,
                        vat_period_key,
                        vat_treatment,
                        vat_code,
                        net_amount,
                        vat_amount,
                        gross_amount,
                        recoverable_flag,
                        reverse_charge_flag,
                        box_mapping_json,
                        review_required
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                    """,
                    (
                        vat_entry_id,
                        ledger_entry_id,
                        "current",
                        decision.vat_treatment,
                        None,
                        str(net_amount),
                        str(vat_amount),
                        str(gross_amount),
                        1 if decision.vat_treatment == "standard_input" else 0,
                        "{}",
                        1 if requires_review else 0,
                    ),
                )

                applied += 1
                if requires_review:
                    review_required += 1

    return {"transactions_processed": applied, "review_required": review_required}


def vat_summary(db_path: str | Path) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                vat_treatment,
                COUNT(*) AS entry_count,
                COALESCE(SUM(CAST(net_amount AS NUMERIC)), 0) AS total_net,
                COALESCE(SUM(CAST(vat_amount AS NUMERIC)), 0) AS total_vat,
                COALESCE(SUM(CAST(gross_amount AS NUMERIC)), 0) AS total_gross,
                SUM(review_required) AS review_required_count
            FROM vat_entry
            GROUP BY vat_treatment
            ORDER BY vat_treatment ASC
            """
        ).fetchall()
    return [dict(row) for row in rows]
