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
from uk_accounting.engine.documents.intake import ingest_documents
from uk_accounting.engine.exports.reports import build_exports
from uk_accounting.engine.ingestion.csv_import import CsvMapping, import_csv_transactions
from uk_accounting.engine.matching.pipeline import (
    list_unmatched_documents,
    list_unmatched_transactions,
    run_matching_pipeline,
)
from uk_accounting.engine.query.transactions import list_transactions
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
    import_csv.add_argument("--booking-date", required=True, help="CSV column name for booking date.")
    import_csv.add_argument("--amount", required=True, help="CSV column name for amount.")
    import_csv.add_argument("--currency", required=True, help="CSV column name for currency.")
    import_csv.add_argument("--description", help="CSV column name for description.")
    import_csv.add_argument("--reference", help="CSV column name for reference.")
    import_csv.add_argument("--counterparty-name", help="CSV column name for counterparty name.")
    import_csv.add_argument("--value-date", help="CSV column name for value date.")
    import_csv.add_argument("--balance-after", help="CSV column name for balance after transaction.")
    import_csv.add_argument("--source-account-id", default="default_account", help="Logical source account ID.")
    import_csv.add_argument("--source-account-type", default="bank", help="Logical source account type.")
    import_csv.add_argument("--date-format", default="%Y-%m-%d", help="Python datetime format for date columns.")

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
    booking_date = _normalize_mapping_value("booking_date", args.booking_date, required=True)
    amount = _normalize_mapping_value("amount", args.amount, required=True)
    currency = _normalize_mapping_value("currency", args.currency, required=True)
    description = _normalize_mapping_value("description", args.description, required=False)
    reference = _normalize_mapping_value("reference", args.reference, required=False)
    counterparty_name = _normalize_mapping_value("counterparty_name", args.counterparty_name, required=False)
    value_date = _normalize_mapping_value("value_date", args.value_date, required=False)
    balance_after = _normalize_mapping_value("balance_after", args.balance_after, required=False)

    assigned_columns = [
        booking_date,
        amount,
        currency,
        description,
        reference,
        counterparty_name,
        value_date,
        balance_after,
    ]
    active_columns = [column for column in assigned_columns if column is not None]
    if len(active_columns) != len(set(active_columns)):
        raise ValueError("CSV mappings contain duplicate source columns. Each mapping must reference a distinct CSV column.")

    return CsvMapping(
        booking_date=booking_date,
        amount=amount,
        currency=currency,
        description=description,
        reference=reference,
        counterparty_name=counterparty_name,
        value_date=value_date,
        balance_after=balance_after,
        source_account_id=args.source_account_id,
        source_account_type=args.source_account_type,
        date_format=args.date_format,
    )


def validate_csv_mapping_columns(csv_path: str | Path, mapping: CsvMapping) -> None:
    path = Path(csv_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        headers = reader.fieldnames or []

    mapped_columns = [
        mapping.booking_date,
        mapping.amount,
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

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
