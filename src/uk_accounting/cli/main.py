"""CLI entrypoint for scaffold verification, CSV import, and transaction queries.

Recommended save path in your repo:
    src/uk_accounting/cli/main.py
"""

from __future__ import annotations

import argparse
import json

from uk_accounting.engine.ingestion.csv_import import CsvMapping, import_csv_transactions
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

    return parser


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

    mapping = CsvMapping(
        booking_date=args.booking_date,
        amount=args.amount,
        currency=args.currency,
        description=args.description,
        reference=args.reference,
        counterparty_name=args.counterparty_name,
        value_date=args.value_date,
        balance_after=args.balance_after,
        source_account_id=args.source_account_id,
        source_account_type=args.source_account_type,
        date_format=args.date_format,
    )

    records = import_csv_transactions(args.csv_path, mapping)
    result = import_transaction_batch(records, db_path=settings.db_path)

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

    rows = list_transactions(
        settings.db_path,
        limit=args.limit,
        period=args.period,
        direction=args.direction,
    )

    payload = {
        "count": len(rows),
        "transactions": rows,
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

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
