from __future__ import annotations

import json
from pathlib import Path

from tests.test_matching_pipeline import add_transaction, setup_db
from uk_accounting.engine.sole_trader.mtd_it import enable_sole_trader_mode, prepare_mtd_it_updates


def test_enable_sole_trader_profile(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    result = enable_sole_trader_mode(
        workspace,
        legal_name="Jane Example",
        trading_name="Example Services",
        utr="1234567890",
        national_insurance_number="QQ123456C",
    )
    entity_path = Path(result["entity_path"])
    payload = json.loads(entity_path.read_text(encoding="utf-8"))
    assert payload["entity"]["entity_type"] == "sole_trader"
    assert payload["entity"]["mtd_it_mode"] is True
    assert payload["mtd_it_ruleset"]["income_categories"]


def test_prepare_mtd_it_updates(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    add_transaction(db_path, transaction_id="txn-mtd-1", booking_date="2026-04-10", amount_minor=10000)
    add_transaction(db_path, transaction_id="txn-mtd-2", booking_date="2026-07-10", amount_minor=-2500)

    output_dir = tmp_path / "mtd-it"
    outputs = prepare_mtd_it_updates(db_path, output_dir, tax_year_start=2026)
    quarterly = json.loads(Path(outputs["quarterly_update"]).read_text(encoding="utf-8"))
    annual = json.loads(Path(outputs["annual_update"]).read_text(encoding="utf-8"))

    assert quarterly["quarters"]["2026-Q1"]["inflow_minor"] == 10000
    assert quarterly["quarters"]["2026-Q2"]["outflow_minor"] == -2500
    assert annual["annual_summary"]["net_minor"] == 7500
