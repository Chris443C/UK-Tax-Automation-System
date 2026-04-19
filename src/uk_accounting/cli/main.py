"""Minimal CLI entrypoint for scaffold verification.

Recommended save path in your repo:
    src/uk_accounting/cli/main.py
"""

from __future__ import annotations

import json
from pathlib import Path

from uk_accounting.settings import load_settings
from uk_accounting.storage.files import ensure_standard_subdirs
from uk_accounting.storage.sqlite import healthcheck


def main() -> int:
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


if __name__ == "__main__":
    raise SystemExit(main())
