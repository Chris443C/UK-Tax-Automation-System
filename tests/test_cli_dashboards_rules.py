from __future__ import annotations

import json
import sqlite3
from argparse import Namespace
from pathlib import Path

import pytest

from tests.test_matching_pipeline import setup_db
from tests.test_review_queue import prepare_unresolved_state
from uk_accounting.cli.main import (
    command_counterparty_rules_delete,
    command_counterparty_rules_list,
    command_counterparty_rules_upsert,
    command_dashboard_exports,
    command_dashboard_filings,
    command_dashboard_integrations,
    command_dashboard_unresolved,
    command_hmrc_vat_sync,
    command_refresh_review_queue,
)


def test_cli_dashboards_and_rule_editor(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    db_path = setup_db(tmp_path)
    capsys.readouterr()
    workspace = tmp_path / "workspace"
    prepare_unresolved_state(db_path)

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO filing_obligation (
                obligation_id, obligation_type, period_key, due_date, status, source
            ) VALUES ('obl-cli-1', 'vat_return', '2026-Q1', '2026-05-07', 'open', 'manual')
            """
        )
        conn.commit()

    export_dir = workspace / "05-deliverables" / "exports"
    export_dir.mkdir(parents=True, exist_ok=True)
    (export_dir / "sample.json").write_text("{}", encoding="utf-8")

    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))
    assert command_refresh_review_queue() == 0
    capsys.readouterr()

    assert command_dashboard_unresolved() == 0
    unresolved_payload = json.loads(capsys.readouterr().out)
    assert unresolved_payload["open_review_cases"] >= 1

    assert command_dashboard_filings() == 0
    filing_payload = json.loads(capsys.readouterr().out)
    assert filing_payload["status_counts"]

    assert command_hmrc_vat_sync(Namespace(mode=None)) == 0
    capsys.readouterr()

    assert command_dashboard_integrations() == 0
    integration_payload = json.loads(capsys.readouterr().out)
    assert integration_payload["status_counts"]

    assert command_dashboard_exports(Namespace(output_dir=str(export_dir))) == 0
    export_payload = json.loads(capsys.readouterr().out)
    assert export_payload["count"] == 1

    assert command_counterparty_rules_upsert(
        Namespace(
            name="CLI Vendor",
            category="software",
            vat_treatment="standard_input",
            notes="cli test",
            disabled=False,
        )
    ) == 0
    capsys.readouterr()

    assert command_counterparty_rules_list() == 0
    rules_payload = json.loads(capsys.readouterr().out)
    assert any(item["display_name"] == "CLI Vendor" for item in rules_payload["rules"])

    assert command_counterparty_rules_delete(Namespace(name="CLI Vendor")) == 0
    delete_payload = json.loads(capsys.readouterr().out)
    assert delete_payload["deleted"] == 1
