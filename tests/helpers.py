from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIGRATE_PATH = ROOT / "migrations" / "migrate.py"


def load_migrate_module():
    spec = importlib.util.spec_from_file_location("uk_accounting_migrate", MIGRATE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load migration module from {MIGRATE_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
