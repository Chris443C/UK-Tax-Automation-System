"""Workspace bootstrap helpers.

Recommended save path in your repo:
    src/uk_accounting/bootstrap_workspace.py

Usage examples from repo root:
    python -m uk_accounting.bootstrap_workspace
    python src/uk_accounting/bootstrap_workspace.py --workspace ./workspace
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterable

DEFAULT_DIRS = [
    "00-entity",
    "01-intake/bank-statements",
    "01-intake/invoices-in",
    "01-intake/invoices-out",
    "01-intake/receipts",
    "01-intake/payroll",
    "01-intake/hmrc",
    "01-intake/correspondence",
    "02-normalized/transactions",
    "02-normalized/documents",
    "02-normalized/extracted-fields",
    "02-normalized/matches",
    "03-ledger",
    "04-status",
    "05-deliverables/exports",
    "05-deliverables/vat",
    "05-deliverables/year-end",
    "05-deliverables/payroll",
    "05-deliverables/accountant-pack",
    "06-knowledge-base/atoms",
    "06-knowledge-base/wiki",
    "06-knowledge-base/hmrc-guidance",
    "06-knowledge-base/internal-rules",
    ".planning",
    "data",
    "logs",
    "temp",
]

DEFAULT_FILES = {
    "00-entity/entity.json": {
        "entity": {
            "legal_name": "Example Ltd",
            "trading_name": "Example",
            "company_number": "",
            "utr": "",
            "vat_number": "",
            "country": "UK",
            "base_currency": "GBP",
            "incorporation_date": "",
            "accounting_reference_date": "",
            "entity_type": "private_limited_company",
            "vat_registered": False,
            "payroll_enabled": False,
            "companies_house_filing_required": True,
            "corporation_tax_required": True,
        },
        "contacts": {
            "director_names": [],
            "accountant_name": "",
            "accountant_email": "",
        },
        "systems": {
            "primary_email_provider": "microsoft_365",
            "accounting_basis": "accrual",
            "storage_mode": "local_first",
        },
    },
    "00-entity/tax-profile.json": {
        "tax_profile": {
            "vat": {
                "enabled": True,
                "scheme": "standard",
                "basis": "invoice",
                "stagger_group": "monthly_default",
                "return_frequency": "quarterly",
                "partial_exemption": False,
                "flat_rate_scheme": False,
            },
            "corporation_tax": {
                "enabled": True,
                "payment_workflow_enabled": True,
                "filing_workflow_enabled": True,
            },
            "payroll": {
                "enabled": False,
                "pay_frequency": "monthly",
            },
            "director": {
                "salary_model": "minimal_salary_plus_dividends",
                "director_loan_tracking_enabled": True,
                "dividend_tracking_enabled": True,
            },
        }
    },
    "00-entity/counterparties.json": {
        "counterparties": []
    },
    "04-status/reconciliation-status.json": {
        "status": "not_started",
        "notes": "",
    },
    "04-status/filing-status.json": {
        "vat": {},
        "corporation_tax": {},
        "companies_house": {},
        "payroll": {},
    },
    "04-status/review-queue.json": {
        "open_cases": []
    },
    "04-status/deadlines.json": {
        "obligations": []
    },
    ".planning/open-questions.md": "# Open Questions\n\n",
    ".planning/change-log.md": "# Change Log\n\n",
    "05-deliverables/financial-overview.md": "# Financial Overview\n\n",
}


def ensure_directories(workspace: Path, rel_paths: Iterable[str]) -> list[str]:
    created = []
    for rel in rel_paths:
        path = workspace / rel
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
            created.append(str(path))
    return created


def write_file_if_missing(path: Path, content: object) -> bool:
    if path.exists():
        return False

    path.parent.mkdir(parents=True, exist_ok=True)

    if isinstance(content, (dict, list)):
        path.write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8")
    else:
        path.write_text(str(content), encoding="utf-8")
    return True


def bootstrap_workspace(workspace: Path) -> tuple[list[str], list[str], list[str]]:
    created_dirs = ensure_directories(workspace, DEFAULT_DIRS)
    created_files = []
    skipped_files = []

    for rel_path, content in DEFAULT_FILES.items():
        path = workspace / rel_path
        if write_file_if_missing(path, content):
            created_files.append(str(path))
        else:
            skipped_files.append(str(path))

    db_path = workspace / "data" / "app.db"
    if not db_path.exists():
        db_path.touch()
        created_files.append(str(db_path))
    else:
        skipped_files.append(str(db_path))

    return created_dirs, created_files, skipped_files


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Bootstrap the uk-accounting workspace.")
    parser.add_argument(
        "--workspace",
        default="workspace",
        help="Path to the workspace root. Defaults to ./workspace",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()

    created_dirs, created_files, skipped_files = bootstrap_workspace(workspace)

    print("")
    print(f"Workspace bootstrapped at: {workspace}")
    print("")

    if created_dirs:
        print("Created directories:")
        for item in created_dirs:
            print(f"  - {item}")
        print("")

    if created_files:
        print("Created files:")
        for item in created_files:
            print(f"  - {item}")
        print("")

    if skipped_files:
        print("Skipped existing files:")
        for item in skipped_files:
            print(f"  - {item}")
        print("")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
