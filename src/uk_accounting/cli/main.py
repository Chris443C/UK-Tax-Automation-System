"""CLI entrypoint for scaffold verification, CSV import, and transaction queries.

Recommended save path in your repo:
    src/uk_accounting/cli/main.py
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from uk_accounting.engine.categorisation.vat import run_categorisation_and_vat, vat_summary
from uk_accounting.engine.categorisation.counterparty_rules import (
    delete_counterparty_rule,
    list_counterparty_rules,
    upsert_counterparty_rule,
)
from uk_accounting.engine.ingestion.adapters import get_adapter_mapping, list_supported_adapters
from uk_accounting.engine.dashboards.operations import (
    export_browser,
    filing_status_dashboard,
    integration_health_dashboard,
    unresolved_work_dashboard,
)
from uk_accounting.engine.documents.intake import ingest_documents
from uk_accounting.engine.exports.reports import build_exports
from uk_accounting.engine.ingestion.csv_import import CsvMapping, import_csv_transactions
from uk_accounting.engine.matching.pipeline import (
    list_unmatched_documents,
    list_unmatched_transactions,
    run_matching_pipeline,
)
from uk_accounting.engine.query.transactions import list_transactions
from uk_accounting.engine.review_queue.layer import (
    list_review_cases,
    log_override,
    refresh_review_queue,
    update_review_case_status,
)
from uk_accounting.engine.hmrc.vat_integration import hmrc_vat_status, submit_vat_return, sync_hmrc_vat_obligations
from uk_accounting.engine.year_end.pack import build_year_end_pack
from uk_accounting.engine.payroll.support import ensure_fps_eps_reminders, import_payroll_csv, payroll_review_summary
from uk_accounting.engine.sole_trader.mtd_it import enable_sole_trader_mode, prepare_mtd_it_updates
from uk_accounting.engine.automation.advanced import (
    generate_accountant_question_pack,
    import_open_banking_transactions,
    mock_open_banking_transactions,
    open_banking_connector_status,
    run_anomaly_scan,
    suggest_reference_matches,
)
from uk_accounting.engine.integrations.readiness import IntegrationConfigError
from uk_accounting.settings import load_settings
from uk_accounting.storage.files import ensure_standard_subdirs
from uk_accounting.storage.repositories import import_transaction_batch
from uk_accounting.storage.sqlite import healthcheck


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="uk_accounting")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("health", help="Print workspace and DB health information.")

    import_csv = subparsers.add_parser("import-csv", help="Import a CSV file into raw_transaction and normalized_transaction.")
    import_csv.add_argument("csv_path", help="Path to the CSV file.")
    import_csv.add_argument("--booking-date", help="CSV column name for booking date.")
    import_csv.add_argument("--amount", help="CSV column name for amount.")
    import_csv.add_argument("--amount-in", help="CSV column name for inflow amount (optional adapter mode).")
    import_csv.add_argument("--amount-out", help="CSV column name for outflow amount (optional adapter mode).")
    import_csv.add_argument("--currency", help="CSV column name for currency.")
    import_csv.add_argument("--description", help="CSV column name for description.")
    import_csv.add_argument("--reference", help="CSV column name for reference.")
    import_csv.add_argument("--counterparty-name", help="CSV column name for counterparty name.")
    import_csv.add_argument("--value-date", help="CSV column name for value date.")
    import_csv.add_argument("--balance-after", help="CSV column name for balance after transaction.")
    import_csv.add_argument("--adapter", choices=list_supported_adapters(), help="Optional bank CSV adapter preset.")
    import_csv.add_argument("--source-account-id", default="default_account", help="Logical source account ID.")
    import_csv.add_argument("--source-account-type", default="bank", help="Logical source account type.")
    import_csv.add_argument(
        "--date-format",
        default=None,
        help="Python datetime format for date columns. Supports multiple formats separated by '|'.",
    )

    list_tx = subparsers.add_parser("list-transactions", help="List imported normalized transactions.")
    list_tx.add_argument("--limit", type=int, default=50, help="Maximum number of transactions to return.")
    list_tx.add_argument("--period", help="Optional period filter, e.g. 2026-Q2.")
    list_tx.add_argument("--direction", choices=["inflow", "outflow", "neutral"], help="Optional direction filter.")

    intake_docs = subparsers.add_parser("intake-documents", help="Ingest document files from an intake directory.")
    intake_docs.add_argument(
        "--intake-dir",
        help="Optional path override for intake directory. Defaults to <workspace>/01-intake.",
    )

    subparsers.add_parser("match-documents", help="Run deterministic document-to-transaction matching.")
    subparsers.add_parser("list-unmatched-transactions", help="List transactions with no matched document.")
    subparsers.add_parser("list-unmatched-documents", help="List documents with no matched transaction.")
    subparsers.add_parser("categorise-vat", help="Run deterministic categorisation and VAT treatment.")
    subparsers.add_parser("vat-summary", help="Show VAT treatment summary totals.")
    export_pack = subparsers.add_parser("export-pack", help="Generate accountant-ready export deliverables.")
    export_pack.add_argument(
        "--output-dir",
        help="Optional output directory override. Defaults to <workspace>/05-deliverables/exports.",
    )
    subparsers.add_parser("refresh-review-queue", help="Generate/update review queue cases from unresolved signals.")
    list_review = subparsers.add_parser("list-review-cases", help="List review queue cases.")
    list_review.add_argument("--status", choices=["open", "in_progress", "resolved", "dismissed"], help="Optional status filter.")

    update_review = subparsers.add_parser("update-review-case", help="Update review case status.")
    update_review.add_argument("review_case_id", help="Review case ID to update.")
    update_review.add_argument("--status", required=True, choices=["open", "in_progress", "resolved", "dismissed"], help="New review case status.")
    update_review.add_argument("--owner", help="Optional case owner.")
    update_review.add_argument("--resolution-notes", help="Optional resolution notes.")

    override_log = subparsers.add_parser("log-override", help="Record an override log entry.")
    override_log.add_argument("--entity-type", required=True, help="Entity type.")
    override_log.add_argument("--entity-id", required=True, help="Entity ID.")
    override_log.add_argument("--field-name", required=True, help="Field name changed.")
    override_log.add_argument("--old-value", help="Previous value.")
    override_log.add_argument("--new-value", help="New value.")
    override_log.add_argument("--changed-by", required=True, help="Operator identifier.")
    override_log.add_argument("--reason", help="Optional reason for override.")

    subparsers.add_parser("dashboard-unresolved", help="Show unresolved operational workload dashboard.")
    subparsers.add_parser("dashboard-filings", help="Show filing obligation status dashboard.")
    subparsers.add_parser("dashboard-integrations", help="Show integration observability health summary.")
    dashboard_exports = subparsers.add_parser("dashboard-exports", help="Browse generated export files.")
    dashboard_exports.add_argument(
        "--output-dir",
        help="Optional export directory override. Defaults to <workspace>/05-deliverables/exports.",
    )

    subparsers.add_parser("counterparty-rules-list", help="List counterparty categorisation rules.")
    rules_upsert = subparsers.add_parser("counterparty-rules-upsert", help="Create or update a counterparty rule.")
    rules_upsert.add_argument("--name", required=True, help="Counterparty display name pattern.")
    rules_upsert.add_argument("--category", required=True, help="Default category.")
    rules_upsert.add_argument("--vat-treatment", required=True, help="Default VAT treatment.")
    rules_upsert.add_argument("--notes", help="Optional notes.")
    rules_upsert.add_argument("--disabled", action="store_true", help="Disable this rule from matching.")

    rules_delete = subparsers.add_parser("counterparty-rules-delete", help="Delete a counterparty rule.")
    rules_delete.add_argument("--name", required=True, help="Counterparty display name pattern.")

    hmrc_sync = subparsers.add_parser("hmrc-vat-sync", help="Sync HMRC VAT obligations (mock by default, sandbox/live opt-in).")
    hmrc_sync.add_argument("--mode", choices=["mock", "sandbox", "live"], help="Integration mode override.")
    subparsers.add_parser("hmrc-vat-status", help="List HMRC VAT filing status (mock/offline mode).")
    vat_submit = subparsers.add_parser("hmrc-vat-submit", help="Submit HMRC VAT return (controlled mock workflow).")
    vat_submit.add_argument("--obligation-id", required=True, help="VAT obligation ID.")
    vat_submit.add_argument("--submitted-by", required=True, help="Operator identity for audit trail.")
    vat_submit.add_argument("--confirm", action="store_true", help="Explicit confirmation flag required for submission.")
    vat_submit.add_argument("--mode", choices=["mock", "sandbox", "live"], help="Integration mode override.")
    vat_submit.add_argument(
        "--execute-submission",
        action="store_true",
        help="Execute sandbox/live submission workflow. Without this flag, sandbox/live runs as dry-run.",
    )
    year_end = subparsers.add_parser("year-end-pack", help="Generate year-end accountant pack outputs.")
    year_end.add_argument(
        "--output-dir",
        help="Optional output directory override. Defaults to <workspace>/05-deliverables/year-end.",
    )
    payroll_import = subparsers.add_parser("payroll-import-csv", help="Import payroll records from CSV.")
    payroll_import.add_argument("csv_path", help="Path to payroll CSV file.")
    payroll_reminders = subparsers.add_parser("payroll-reminders", help="Ensure FPS/EPS reminder obligations for a period.")
    payroll_reminders.add_argument("--period-key", required=True, help="Period key in YYYY-MM format.")
    subparsers.add_parser("payroll-review-summary", help="Summarize payroll evidence and review-case status.")
    sole_trader = subparsers.add_parser("sole-trader-enable", help="Enable sole-trader / MTD IT mode profile.")
    sole_trader.add_argument("--legal-name", required=True, help="Legal name for sole trader profile.")
    sole_trader.add_argument("--trading-name", help="Trading name.")
    sole_trader.add_argument("--utr", help="Unique Taxpayer Reference.")
    sole_trader.add_argument("--nino", help="National Insurance number.")

    mtd_prepare = subparsers.add_parser("mtd-it-prepare", help="Prepare MTD IT quarterly and annual update packs.")
    mtd_prepare.add_argument("--tax-year-start", required=True, type=int, help="Tax year start (e.g. 2026).")
    mtd_prepare.add_argument(
        "--output-dir",
        help="Optional output directory override. Defaults to <workspace>/05-deliverables/year-end/mtd-it.",
    )
    subparsers.add_parser("automation-open-banking-status", help="Show open banking connector scaffold status.")
    ob_import = subparsers.add_parser(
        "automation-open-banking-import",
        help="Import deterministic open banking sandbox payloads through normalized transaction flow.",
    )
    ob_import.add_argument("--mode", choices=["mock", "sandbox", "live"], help="Integration mode override.")
    subparsers.add_parser("automation-open-banking-mock-transactions", help="Show deterministic mock open banking transaction fixture payloads.")
    subparsers.add_parser("automation-anomaly-scan", help="Run anomaly detection scan and signal generation.")
    subparsers.add_parser("automation-reference-suggestions", help="Generate smarter reference match suggestions.")
    question_pack = subparsers.add_parser("automation-question-pack", help="Generate accountant question pack from open review cases.")
    question_pack.add_argument(
        "--output-dir",
        help="Optional output directory override. Defaults to <workspace>/05-deliverables/accountant-pack.",
    )

    return parser


def fail_cli(message: str) -> int:
    print(f"Error: {message}", file=sys.stderr)
    return 2


def validate_limit(limit: int) -> int:
    if limit < 0:
        raise ValueError("--limit must be >= 0. Use 0 for an empty result set.")
    return limit


def _normalize_mapping_value(column_name: str, value: str | None, *, required: bool) -> str | None:
    if value is None:
        if required:
            raise ValueError(f"Missing required mapping for '{column_name}'.")
        return None
    normalized = value.strip()
    if not normalized and required:
        raise ValueError(f"Mapping for '{column_name}' cannot be blank.")
    if not normalized:
        return None
    return normalized


def validate_csv_mapping_inputs(args: argparse.Namespace) -> CsvMapping:
    adapter_name = getattr(args, "adapter", None)
    adapter_mapping = get_adapter_mapping(adapter_name) if adapter_name else None

    booking_date = _normalize_mapping_value(
        "booking_date",
        getattr(args, "booking_date", None) or (adapter_mapping.booking_date if adapter_mapping else None),
        required=True,
    )
    amount = _normalize_mapping_value(
        "amount",
        getattr(args, "amount", None) or (adapter_mapping.amount if adapter_mapping else None),
        required=False,
    )
    explicit_amount = getattr(args, "amount", None)
    if explicit_amount is not None and not explicit_amount.strip():
        raise ValueError("Mapping for 'amount' cannot be blank.")
    amount_in = _normalize_mapping_value(
        "amount_in",
        getattr(args, "amount_in", None) or (adapter_mapping.amount_in if adapter_mapping else None),
        required=False,
    )
    amount_out = _normalize_mapping_value(
        "amount_out",
        getattr(args, "amount_out", None) or (adapter_mapping.amount_out if adapter_mapping else None),
        required=False,
    )
    currency = _normalize_mapping_value(
        "currency",
        getattr(args, "currency", None) or (adapter_mapping.currency if adapter_mapping else None),
        required=True,
    )
    description = _normalize_mapping_value(
        "description",
        getattr(args, "description", None) or (adapter_mapping.description if adapter_mapping else None),
        required=False,
    )
    reference = _normalize_mapping_value(
        "reference",
        getattr(args, "reference", None) or (adapter_mapping.reference if adapter_mapping else None),
        required=False,
    )
    counterparty_name = _normalize_mapping_value(
        "counterparty_name",
        getattr(args, "counterparty_name", None) or (adapter_mapping.counterparty_name if adapter_mapping else None),
        required=False,
    )
    value_date = _normalize_mapping_value(
        "value_date",
        getattr(args, "value_date", None) or (adapter_mapping.value_date if adapter_mapping else None),
        required=False,
    )
    balance_after = _normalize_mapping_value(
        "balance_after",
        getattr(args, "balance_after", None) or (adapter_mapping.balance_after if adapter_mapping else None),
        required=False,
    )
    date_format = getattr(args, "date_format", None) or (adapter_mapping.date_format if adapter_mapping else "%Y-%m-%d")
    delimiter = adapter_mapping.delimiter if adapter_mapping else None

    if not amount and not (amount_in and amount_out):
        raise ValueError("Provide either --amount or both --amount-in and --amount-out (or use --adapter).")

    strict_unique_columns = [
        booking_date,
        amount,
        amount_in,
        amount_out,
        currency,
        reference,
        value_date,
        balance_after,
    ]
    active_columns = [column for column in strict_unique_columns if column is not None]
    if len(active_columns) != len(set(active_columns)):
        raise ValueError("CSV mappings contain duplicate source columns. Each mapping must reference a distinct CSV column.")

    return CsvMapping(
        booking_date=booking_date,
        currency=currency,
        amount=amount,
        amount_in=amount_in,
        amount_out=amount_out,
        description=description,
        reference=reference,
        counterparty_name=counterparty_name,
        value_date=value_date,
        balance_after=balance_after,
        source_account_id=args.source_account_id,
        source_account_type=args.source_account_type,
        date_format=date_format,
        delimiter=delimiter,
    )


def validate_csv_mapping_columns(csv_path: str | Path, mapping: CsvMapping) -> None:
    path = Path(csv_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file, delimiter=mapping.delimiter or ",")
        headers = reader.fieldnames or []

    mapped_columns = [
        mapping.booking_date,
        mapping.amount,
        mapping.amount_in,
        mapping.amount_out,
        mapping.currency,
        mapping.description,
        mapping.reference,
        mapping.counterparty_name,
        mapping.value_date,
        mapping.balance_after,
    ]
    required_columns = {column for column in mapped_columns if column}
    available_columns = set(headers)
    missing = sorted(required_columns - available_columns)
    if missing:
        raise ValueError(
            "CSV mapping columns not found: "
            + ", ".join(missing)
            + ". Available columns: "
            + ", ".join(headers)
        )


def command_health() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    db_info = healthcheck(settings.db_path)

    payload = {
        "environment": settings.environment,
        "workspace": str(settings.workspace),
        "db_path": str(settings.db_path),
        "db_exists": db_info["exists"],
        "tables": db_info["tables"],
    }

    print(json.dumps(payload, indent=2))
    return 0


def command_import_csv(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)

    try:
        mapping = validate_csv_mapping_inputs(args)
        validate_csv_mapping_columns(args.csv_path, mapping)
        records = import_csv_transactions(args.csv_path, mapping)
        result = import_transaction_batch(records, db_path=settings.db_path)
    except (FileNotFoundError, ValueError, KeyError) as exc:
        return fail_cli(str(exc))

    payload = {
        "csv_path": args.csv_path,
        "records_received": result["records_received"],
        "raw_inserted": result["raw_inserted"],
        "normalized_inserted": result["normalized_inserted"],
        "db_path": str(settings.db_path),
    }
    print(json.dumps(payload, indent=2))
    return 0


def command_list_transactions(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)

    try:
        limit = validate_limit(args.limit)
    except ValueError as exc:
        return fail_cli(str(exc))

    rows = list_transactions(
        settings.db_path,
        limit=limit,
        period=args.period,
        direction=args.direction,
    )

    payload = {
        "count": len(rows),
        "transactions": rows,
    }
    print(json.dumps(payload, indent=2))
    return 0


def command_intake_documents(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    intake_dir = Path(args.intake_dir).resolve() if args.intake_dir else (settings.workspace / "01-intake")
    result = ingest_documents(intake_dir, settings.workspace, settings.db_path)
    payload = {
        "intake_dir": str(intake_dir),
        **result,
        "db_path": str(settings.db_path),
    }
    print(json.dumps(payload, indent=2))
    return 0


def command_match_documents() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    result = run_matching_pipeline(settings.db_path)
    payload = {
        **result,
        "db_path": str(settings.db_path),
    }
    print(json.dumps(payload, indent=2))
    return 0


def command_list_unmatched_transactions() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    rows = list_unmatched_transactions(settings.db_path)
    payload = {
        "count": len(rows),
        "transactions": rows,
    }
    print(json.dumps(payload, indent=2))
    return 0


def command_list_unmatched_documents() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    rows = list_unmatched_documents(settings.db_path)
    payload = {
        "count": len(rows),
        "documents": rows,
    }
    print(json.dumps(payload, indent=2))
    return 0


def command_categorise_vat() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    result = run_categorisation_and_vat(settings.db_path)
    payload = {
        **result,
        "db_path": str(settings.db_path),
    }
    print(json.dumps(payload, indent=2))
    return 0


def command_vat_summary() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    rows = vat_summary(settings.db_path)
    payload = {
        "count": len(rows),
        "summary": rows,
    }
    print(json.dumps(payload, indent=2))
    return 0


def command_export_pack(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    output_dir = Path(args.output_dir).resolve() if args.output_dir else settings.workspace / "05-deliverables" / "exports"
    outputs = build_exports(settings.db_path, output_dir)
    payload = {
        "output_dir": str(output_dir),
        "outputs": outputs,
    }
    print(json.dumps(payload, indent=2))
    return 0


def command_refresh_review_queue() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    result = refresh_review_queue(settings.db_path)
    payload = {
        **result,
        "db_path": str(settings.db_path),
    }
    print(json.dumps(payload, indent=2))
    return 0


def command_list_review_cases(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    rows = list_review_cases(settings.db_path, status=args.status)
    payload = {"count": len(rows), "cases": rows}
    print(json.dumps(payload, indent=2))
    return 0


def command_update_review_case(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    update_review_case_status(
        settings.db_path,
        review_case_id=args.review_case_id,
        status=args.status,
        owner=args.owner,
        resolution_notes=args.resolution_notes,
    )
    payload = {
        "review_case_id": args.review_case_id,
        "status": args.status,
    }
    print(json.dumps(payload, indent=2))
    return 0


def command_log_override(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    override_id = log_override(
        settings.db_path,
        entity_type=args.entity_type,
        entity_id=args.entity_id,
        field_name=args.field_name,
        old_value=args.old_value,
        new_value=args.new_value,
        changed_by=args.changed_by,
        reason=args.reason,
    )
    payload = {"override_id": override_id}
    print(json.dumps(payload, indent=2))
    return 0


def command_dashboard_unresolved() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    payload = unresolved_work_dashboard(settings.db_path)
    print(json.dumps(payload, indent=2))
    return 0


def command_dashboard_filings() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    payload = filing_status_dashboard(settings.db_path)
    print(json.dumps(payload, indent=2))
    return 0


def command_dashboard_exports(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    export_dir = Path(args.output_dir).resolve() if args.output_dir else settings.workspace / "05-deliverables" / "exports"
    payload = {
        "count": 0,
        "files": [],
    }
    files = export_browser(export_dir)
    payload["count"] = len(files)
    payload["files"] = files
    print(json.dumps(payload, indent=2))
    return 0


def command_dashboard_integrations() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    payload = integration_health_dashboard(settings.db_path)
    print(json.dumps(payload, indent=2))
    return 0


def command_counterparty_rules_list() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    rules = list_counterparty_rules(settings.db_path)
    payload = {"count": len(rules), "rules": rules}
    print(json.dumps(payload, indent=2))
    return 0


def command_counterparty_rules_upsert(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    counterparty_id = upsert_counterparty_rule(
        settings.db_path,
        display_name=args.name,
        default_category=args.category,
        default_vat_treatment=args.vat_treatment,
        notes=args.notes,
        auto_match_enabled=not args.disabled,
    )
    payload = {"counterparty_id": counterparty_id}
    print(json.dumps(payload, indent=2))
    return 0


def command_counterparty_rules_delete(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    deleted = delete_counterparty_rule(settings.db_path, args.name)
    payload = {"deleted": deleted}
    print(json.dumps(payload, indent=2))
    return 0


def command_hmrc_vat_sync(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    try:
        payload = sync_hmrc_vat_obligations(settings.db_path, mode=args.mode)
    except IntegrationConfigError as exc:
        return fail_cli(str(exc))
    print(json.dumps(payload, indent=2))
    return 0


def command_hmrc_vat_status() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    rows = hmrc_vat_status(settings.db_path)
    payload = {"count": len(rows), "obligations": rows}
    print(json.dumps(payload, indent=2))
    return 0


def command_hmrc_vat_submit(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    try:
        payload = submit_vat_return(
            settings.db_path,
            obligation_id=args.obligation_id,
            submitted_by=args.submitted_by,
            confirm=args.confirm,
            mode=args.mode,
            execute_submission=args.execute_submission,
        )
    except IntegrationConfigError as exc:
        return fail_cli(str(exc))
    print(json.dumps(payload, indent=2))
    return 0


def command_year_end_pack(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    output_dir = Path(args.output_dir).resolve() if args.output_dir else settings.workspace / "05-deliverables" / "year-end"
    outputs = build_year_end_pack(settings.db_path, output_dir)
    payload = {"output_dir": str(output_dir), "outputs": outputs}
    print(json.dumps(payload, indent=2))
    return 0


def command_payroll_import_csv(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    result = import_payroll_csv(args.csv_path, settings.db_path)
    print(json.dumps(result, indent=2))
    return 0


def command_payroll_reminders(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    result = ensure_fps_eps_reminders(settings.db_path, args.period_key)
    print(json.dumps(result, indent=2))
    return 0


def command_payroll_review_summary() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    result = payroll_review_summary(settings.db_path)
    print(json.dumps(result, indent=2))
    return 0


def command_sole_trader_enable(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    payload = enable_sole_trader_mode(
        settings.workspace,
        legal_name=args.legal_name,
        trading_name=args.trading_name,
        utr=args.utr,
        national_insurance_number=args.nino,
    )
    print(json.dumps(payload, indent=2))
    return 0


def command_mtd_it_prepare(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    output_dir = Path(args.output_dir).resolve() if args.output_dir else settings.workspace / "05-deliverables" / "year-end" / "mtd-it"
    payload = prepare_mtd_it_updates(
        settings.db_path,
        output_dir,
        tax_year_start=args.tax_year_start,
    )
    print(json.dumps(payload, indent=2))
    return 0


def command_automation_open_banking_status() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    try:
        payload = {"connectors": open_banking_connector_status(db_path=settings.db_path)}
    except IntegrationConfigError as exc:
        return fail_cli(str(exc))
    except RuntimeError as exc:
        return fail_cli(str(exc))
    print(json.dumps(payload, indent=2))
    return 0


def command_automation_open_banking_import(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    try:
        payload = import_open_banking_transactions(settings.db_path, mode=args.mode)
    except IntegrationConfigError as exc:
        return fail_cli(str(exc))
    print(json.dumps(payload, indent=2))
    return 0


def command_automation_open_banking_mock_transactions() -> int:
    payload = {
        "count": len(mock_open_banking_transactions()),
        "transactions": mock_open_banking_transactions(),
    }
    print(json.dumps(payload, indent=2))
    return 0


def command_automation_anomaly_scan() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    payload = run_anomaly_scan(settings.db_path)
    print(json.dumps(payload, indent=2))
    return 0


def command_automation_reference_suggestions() -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    suggestions = suggest_reference_matches(settings.db_path)
    payload = {"count": len(suggestions), "suggestions": suggestions}
    print(json.dumps(payload, indent=2))
    return 0


def command_automation_question_pack(args: argparse.Namespace) -> int:
    settings = load_settings()
    ensure_standard_subdirs(settings.workspace)
    output_dir = Path(args.output_dir).resolve() if args.output_dir else settings.workspace / "05-deliverables" / "accountant-pack"
    payload = generate_accountant_question_pack(settings.db_path, output_dir)
    print(json.dumps(payload, indent=2))
    return 0


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if not args.command or args.command == "health":
        return command_health()

    if args.command == "import-csv":
        return command_import_csv(args)

    if args.command == "list-transactions":
        return command_list_transactions(args)

    if args.command == "intake-documents":
        return command_intake_documents(args)

    if args.command == "match-documents":
        return command_match_documents()

    if args.command == "list-unmatched-transactions":
        return command_list_unmatched_transactions()

    if args.command == "list-unmatched-documents":
        return command_list_unmatched_documents()

    if args.command == "categorise-vat":
        return command_categorise_vat()

    if args.command == "vat-summary":
        return command_vat_summary()

    if args.command == "export-pack":
        return command_export_pack(args)

    if args.command == "refresh-review-queue":
        return command_refresh_review_queue()

    if args.command == "list-review-cases":
        return command_list_review_cases(args)

    if args.command == "update-review-case":
        return command_update_review_case(args)

    if args.command == "log-override":
        return command_log_override(args)

    if args.command == "dashboard-unresolved":
        return command_dashboard_unresolved()

    if args.command == "dashboard-filings":
        return command_dashboard_filings()

    if args.command == "dashboard-integrations":
        return command_dashboard_integrations()

    if args.command == "dashboard-exports":
        return command_dashboard_exports(args)

    if args.command == "counterparty-rules-list":
        return command_counterparty_rules_list()

    if args.command == "counterparty-rules-upsert":
        return command_counterparty_rules_upsert(args)

    if args.command == "counterparty-rules-delete":
        return command_counterparty_rules_delete(args)

    if args.command == "hmrc-vat-sync":
        return command_hmrc_vat_sync(args)

    if args.command == "hmrc-vat-status":
        return command_hmrc_vat_status()

    if args.command == "hmrc-vat-submit":
        return command_hmrc_vat_submit(args)

    if args.command == "year-end-pack":
        return command_year_end_pack(args)

    if args.command == "payroll-import-csv":
        return command_payroll_import_csv(args)

    if args.command == "payroll-reminders":
        return command_payroll_reminders(args)

    if args.command == "payroll-review-summary":
        return command_payroll_review_summary()

    if args.command == "sole-trader-enable":
        return command_sole_trader_enable(args)

    if args.command == "mtd-it-prepare":
        return command_mtd_it_prepare(args)

    if args.command == "automation-open-banking-status":
        return command_automation_open_banking_status()

    if args.command == "automation-open-banking-import":
        return command_automation_open_banking_import(args)

    if args.command == "automation-open-banking-mock-transactions":
        return command_automation_open_banking_mock_transactions()

    if args.command == "automation-anomaly-scan":
        return command_automation_anomaly_scan()

    if args.command == "automation-reference-suggestions":
        return command_automation_reference_suggestions()

    if args.command == "automation-question-pack":
        return command_automation_question_pack(args)

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
