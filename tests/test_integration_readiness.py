from __future__ import annotations

import json
from argparse import Namespace
from pathlib import Path

import pytest

from tests.test_matching_pipeline import setup_db
from uk_accounting.cli.main import command_hmrc_vat_submit, command_hmrc_vat_sync
from uk_accounting.engine.automation.advanced import open_banking_connector_status
from uk_accounting.engine.hmrc.vat_integration import submit_vat_return, sync_hmrc_vat_obligations
from uk_accounting.engine.integrations.readiness import IntegrationConfigError, resolve_integration_mode


def test_default_integration_modes_are_mock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("UK_ACCOUNTING_HMRC_MODE", raising=False)
    monkeypatch.delenv("UK_ACCOUNTING_OPEN_BANKING_MODE", raising=False)
    hmrc_mode = resolve_integration_mode(env_var="UK_ACCOUNTING_HMRC_MODE", explicit_mode=None, default_mode="mock")
    open_banking_mode = resolve_integration_mode(
        env_var="UK_ACCOUNTING_OPEN_BANKING_MODE",
        explicit_mode=None,
        default_mode="mock",
    )
    assert hmrc_mode == "mock"
    assert open_banking_mode == "mock"


def test_hmrc_and_open_banking_require_credentials_in_sandbox() -> None:
    with pytest.raises(IntegrationConfigError):
        sync_hmrc_vat_obligations("workspace/data/app.db", mode="sandbox", environ={})
    with pytest.raises(IntegrationConfigError):
        open_banking_connector_status(mode="sandbox", environ={})


def test_hmrc_live_submission_gate_blocks_without_flag(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    sync_hmrc_vat_obligations(db_path)
    payload = submit_vat_return(
        db_path,
        obligation_id="hmrc-q1-2026",
        submitted_by="qa",
        confirm=True,
        mode="live",
        execute_submission=True,
        environ={
            "UK_ACCOUNTING_HMRC_LIVE_CLIENT_ID": "live-id",
            "UK_ACCOUNTING_HMRC_LIVE_CLIENT_SECRET": "live-secret",
        },
    )
    assert payload["submitted"] is False
    assert payload["mode"] == "live"
    assert "ALLOW_LIVE_SUBMISSION" in payload["reason"]


def test_open_banking_live_connect_gate_blocks_without_flag() -> None:
    payload = open_banking_connector_status(
        mode="live",
        environ={
            "UK_ACCOUNTING_OPEN_BANKING_LIVE_CLIENT_ID": "live-id",
            "UK_ACCOUNTING_OPEN_BANKING_LIVE_CLIENT_SECRET": "live-secret",
        },
    )
    assert payload[0]["mode"] == "live"
    assert payload[0]["status"] == "disabled"


def test_cli_hmrc_sync_and_submit_fail_safely_on_missing_sandbox_credentials(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    db_path = setup_db(tmp_path)
    workspace = tmp_path / "workspace"
    monkeypatch.setenv("UK_ACCOUNTING_WORKSPACE", str(workspace))
    monkeypatch.setenv("UK_ACCOUNTING_DB_PATH", str(db_path))
    capsys.readouterr()

    sync_code = command_hmrc_vat_sync(Namespace(mode="sandbox"))
    sync_output = capsys.readouterr().err
    assert sync_code == 2
    assert "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_ID" in sync_output

    submit_code = command_hmrc_vat_submit(
        Namespace(
            obligation_id="hmrc-q1-2026",
            submitted_by="qa",
            confirm=True,
            mode="sandbox",
            execute_submission=False,
        )
    )
    submit_output = capsys.readouterr().err
    assert submit_code == 2
    assert "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_SECRET" in submit_output


def test_credential_state_does_not_expose_secret_values(tmp_path: Path) -> None:
    db_path = setup_db(tmp_path)
    payload = sync_hmrc_vat_obligations(
        db_path,
        mode="sandbox",
        environ={
            "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_ID": "secret-id-value",
            "UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_SECRET": "secret-secret-value",
        },
    )
    serialized = json.dumps(payload)
    assert "secret-id-value" not in serialized
    assert "secret-secret-value" not in serialized
