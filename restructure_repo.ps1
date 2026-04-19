param()

$ErrorActionPreference = "Stop"

$Root = (Get-Location).Path
$CreatedDirs = New-Object System.Collections.Generic.List[string]
$CreatedFiles = New-Object System.Collections.Generic.List[string]
$MovedPaths = New-Object System.Collections.Generic.List[string]
$Skipped = New-Object System.Collections.Generic.List[string]
$Warnings = New-Object System.Collections.Generic.List[string]

function Get-RelativePath {
    param(
        [string]$BasePath,
        [string]$TargetPath
    )

    $baseUri = [System.Uri]((Resolve-Path $BasePath).Path + [System.IO.Path]::DirectorySeparatorChar)
    $targetUri = [System.Uri](if (Test-Path $TargetPath) { (Resolve-Path $TargetPath).Path } else { $TargetPath })
    return [System.Uri]::UnescapeDataString($baseUri.MakeRelativeUri($targetUri).ToString()).Replace('/', '\')
}

function Ensure-Directory {
    param([string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) {
        New-Item -ItemType Directory -Path $Path -Force | Out-Null
        $CreatedDirs.Add((Get-RelativePath -BasePath $Root -TargetPath $Path))
    }
}

function Write-PlaceholderFile {
    param(
        [string]$Path,
        [string]$Content
    )

    if (Test-Path -LiteralPath $Path) {
        $Skipped.Add("file exists: $(Get-RelativePath -BasePath $Root -TargetPath $Path)")
        return
    }

    $parent = Split-Path -Parent $Path
    if ($parent) {
        Ensure-Directory -Path $parent
    }

    [System.IO.File]::WriteAllText($Path, ($Content.TrimEnd() + [Environment]::NewLine), [System.Text.Encoding]::UTF8)
    $CreatedFiles.Add((Get-RelativePath -BasePath $Root -TargetPath $Path))
}

function Move-PathSafely {
    param(
        [string]$Source,
        [string]$Destination
    )

    if (-not (Test-Path -LiteralPath $Source)) {
        $Skipped.Add("missing source: $(Get-RelativePath -BasePath $Root -TargetPath $Source)")
        return
    }

    if (Test-Path -LiteralPath $Destination) {
        $Warnings.Add("destination already exists, not moved: $(Get-RelativePath -BasePath $Root -TargetPath $Source) -> $(Get-RelativePath -BasePath $Root -TargetPath $Destination)")
        return
    }

    $parent = Split-Path -Parent $Destination
    if ($parent) {
        Ensure-Directory -Path $parent
    }

    Move-Item -LiteralPath $Source -Destination $Destination
    $MovedPaths.Add("$(Get-RelativePath -BasePath $Root -TargetPath $Source) -> $(Get-RelativePath -BasePath $Root -TargetPath $Destination)")
}

function Ensure-InitFile {
    param([string]$DirectoryPath)

    Write-PlaceholderFile -Path (Join-Path $DirectoryPath "__init__.py") -Content '"""Package marker."""'
}

$RequiredDirs = @(
    (Join-Path $Root "docs"),
    (Join-Path $Root "migrations"),
    (Join-Path $Root "migrations\sql"),
    (Join-Path $Root "tests"),
    (Join-Path $Root "tests\unit"),
    (Join-Path $Root "tests\integration"),
    (Join-Path $Root "tests\fixtures"),
    (Join-Path $Root "ui"),
    (Join-Path $Root "ui\Pages"),
    (Join-Path $Root "workspace"),
    (Join-Path $Root "workspace\00-entity"),
    (Join-Path $Root "workspace\01-intake"),
    (Join-Path $Root "workspace\02-normalized"),
    (Join-Path $Root "workspace\03-ledger"),
    (Join-Path $Root "workspace\04-status"),
    (Join-Path $Root "workspace\05-deliverables"),
    (Join-Path $Root "workspace\06-knowledge-base"),
    (Join-Path $Root "workspace\.planning"),
    (Join-Path $Root "workspace\data"),
    (Join-Path $Root "workspace\logs"),
    (Join-Path $Root "workspace\temp"),
    (Join-Path $Root "src"),
    (Join-Path $Root "src\uk_accounting"),
    (Join-Path $Root "src\uk_accounting\cli"),
    (Join-Path $Root "src\uk_accounting\engine"),
    (Join-Path $Root "src\uk_accounting\engine\ingestion"),
    (Join-Path $Root "src\uk_accounting\engine\extraction"),
    (Join-Path $Root "src\uk_accounting\engine\matching"),
    (Join-Path $Root "src\uk_accounting\engine\tax_logic"),
    (Join-Path $Root "src\uk_accounting\engine\reconciliation"),
    (Join-Path $Root "src\uk_accounting\integrations"),
    (Join-Path $Root "src\uk_accounting\models"),
    (Join-Path $Root "src\uk_accounting\storage"),
    (Join-Path $Root "src\uk_accounting\utils")
)

foreach ($dir in $RequiredDirs) {
    Ensure-Directory -Path $dir
}

$MoveMap = @(
    @{ Source = (Join-Path $Root "cli"); Destination = (Join-Path $Root "src\uk_accounting\cli") },
    @{ Source = (Join-Path $Root "src\engine"); Destination = (Join-Path $Root "src\uk_accounting\engine") },
    @{ Source = (Join-Path $Root "src\integrations"); Destination = (Join-Path $Root "src\uk_accounting\integrations") },
    @{ Source = (Join-Path $Root "src\models"); Destination = (Join-Path $Root "src\uk_accounting\models") },
    @{ Source = (Join-Path $Root "src\utils"); Destination = (Join-Path $Root "src\uk_accounting\utils") }
)

foreach ($item in $MoveMap) {
    Move-PathSafely -Source $item.Source -Destination $item.Destination
}

$PackageDirs = @(
    (Join-Path $Root "src\uk_accounting"),
    (Join-Path $Root "src\uk_accounting\cli"),
    (Join-Path $Root "src\uk_accounting\engine"),
    (Join-Path $Root "src\uk_accounting\engine\ingestion"),
    (Join-Path $Root "src\uk_accounting\engine\extraction"),
    (Join-Path $Root "src\uk_accounting\engine\matching"),
    (Join-Path $Root "src\uk_accounting\engine\tax_logic"),
    (Join-Path $Root "src\uk_accounting\engine\reconciliation"),
    (Join-Path $Root "src\uk_accounting\integrations"),
    (Join-Path $Root "src\uk_accounting\models"),
    (Join-Path $Root "src\uk_accounting\storage"),
    (Join-Path $Root "src\uk_accounting\utils"),
    (Join-Path $Root "tests")
)

foreach ($pkg in $PackageDirs) {
    Ensure-InitFile -DirectoryPath $pkg
}

Write-PlaceholderFile -Path (Join-Path $Root ".gitignore") -Content @"
__pycache__/
*.pyc
.pytest_cache/
.venv/
.env
workspace/data/
workspace/logs/
workspace/temp/
"@

Write-PlaceholderFile -Path (Join-Path $Root ".env.example") -Content @"
HMRC_CLIENT_ID=
HMRC_CLIENT_SECRET=
HMRC_REDIRECT_URI=
EMAIL_PROVIDER=
EMAIL_USERNAME=
EMAIL_PASSWORD=
"@

Write-PlaceholderFile -Path (Join-Path $Root "README.md") -Content @"
# uk-accounting-tool

Local-first UK accounting and tax automation system.

## Run
```bash
python -m uk_accounting
```
"@

Write-PlaceholderFile -Path (Join-Path $Root "pyproject.toml") -Content @"
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "uk-accounting"
version = "0.1.0"
description = "Local-first UK accounting and tax automation tool"
requires-python = ">=3.11"

[tool.setuptools]
package-dir = {"" = "src"}

[tool.setuptools.packages.find]
where = ["src"]
"@

Write-PlaceholderFile -Path (Join-Path $Root "src\uk_accounting\__main__.py") -Content @"
from uk_accounting.cli.main import main

if __name__ == "__main__":
    raise SystemExit(main())
"@

Write-PlaceholderFile -Path (Join-Path $Root "src\uk_accounting\settings.py") -Content @'
"""Application settings and environment loading."""
'@

Write-PlaceholderFile -Path (Join-Path $Root "src\uk_accounting\bootstrap.py") -Content @'
"""Workspace bootstrap helpers."""
'@

Write-PlaceholderFile -Path (Join-Path $Root "src\uk_accounting\cli\main.py") -Content @"
def main() -> int:
    print(""uk_accounting CLI placeholder"")
    return 0
"@

Write-PlaceholderFile -Path (Join-Path $Root "src\uk_accounting\integrations\hmrc_api.py") -Content @'
"""HMRC API adapter layer.

Transport and authentication only.
Do not place VAT business rules here.
"""
'@

Write-PlaceholderFile -Path (Join-Path $Root "src\uk_accounting\integrations\email_fetcher.py") -Content @'
"""Email ingestion adapter layer."""
'@

$PlaceholderFiles = @(
    @{ Path = (Join-Path $Root "src\uk_accounting\storage\sqlite.py"); Content = '"""SQLite access layer."""' },
    @{ Path = (Join-Path $Root "src\uk_accounting\storage\files.py"); Content = '"""Filesystem access helpers."""' },
    @{ Path = (Join-Path $Root "src\uk_accounting\models\base.py"); Content = '"""Base models and shared schema types."""' },
    @{ Path = (Join-Path $Root "src\uk_accounting\engine\matching\service.py"); Content = '"""Transaction-to-document matching service."""' },
    @{ Path = (Join-Path $Root "src\uk_accounting\engine\reconciliation\service.py"); Content = '"""Ledger and completeness reconciliation service."""' },
    @{ Path = (Join-Path $Root "src\uk_accounting\engine\tax_logic\vat.py"); Content = '"""UK VAT logic module."""' }
)

foreach ($file in $PlaceholderFiles) {
    Write-PlaceholderFile -Path $file.Path -Content $file.Content
}

Write-PlaceholderFile -Path (Join-Path $Root "migrations\README.md") -Content @"
# Migrations

Place ordered SQL migrations in `migrations/sql/`.

Run them with:
```bash
python migrations/migrate.py
```
"@

Write-PlaceholderFile -Path (Join-Path $Root "migrations\migrate.py") -Content @"
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / ""workspace"" / ""data"" / ""app.db""
SQL_DIR = ROOT / ""migrations"" / ""sql""

def main() -> int:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            ""CREATE TABLE IF NOT EXISTS schema_migrations (filename TEXT PRIMARY KEY, applied_at TEXT DEFAULT CURRENT_TIMESTAMP)""
        )
        applied = {row[0] for row in conn.execute(""SELECT filename FROM schema_migrations"")}
        for sql_file in sorted(SQL_DIR.glob(""*.sql"")):
            if sql_file.name in applied:
                continue
            sql = sql_file.read_text(encoding=""utf-8"")
            with conn:
                conn.executescript(sql)
                conn.execute(
                    ""INSERT INTO schema_migrations(filename) VALUES (?)"",
                    (sql_file.name,),
                )
            print(f""Applied {sql_file.name}"")
        return 0
    finally:
        conn.close()

if __name__ == ""__main__"":
    raise SystemExit(main())
"@

Write-PlaceholderFile -Path (Join-Path $Root "migrations\sql\001_initial_schema.sql") -Content @"
CREATE TABLE IF NOT EXISTS entity_profile (
    id INTEGER PRIMARY KEY,
    legal_name TEXT,
    company_number TEXT,
    utr TEXT,
    vat_number TEXT,
    base_currency TEXT
);

CREATE TABLE IF NOT EXISTS counterparty (
    counterparty_id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    type TEXT NOT NULL
);
"@

Write-PlaceholderFile -Path (Join-Path $Root "ui\Program.cs") -Content @"
// Placeholder .NET entrypoint
"@

Write-Host ""
Write-Host "Restructure complete."
Write-Host ""

if ($MovedPaths.Count -gt 0) {
    Write-Host "Moved paths:"
    foreach ($item in $MovedPaths) {
        Write-Host "  - $item"
    }
    Write-Host ""
}

if ($CreatedDirs.Count -gt 0) {
    Write-Host "Created directories:"
    foreach ($item in $CreatedDirs) {
        Write-Host "  - $item"
    }
    Write-Host ""
}

if ($CreatedFiles.Count -gt 0) {
    Write-Host "Created files:"
    foreach ($item in $CreatedFiles) {
        Write-Host "  - $item"
    }
    Write-Host ""
}

if ($Warnings.Count -gt 0) {
    Write-Host "Warnings:"
    foreach ($item in $Warnings) {
        Write-Host "  - $item"
    }
    Write-Host ""
}

if ($Skipped.Count -gt 0) {
    Write-Host "Skipped:"
    foreach ($item in $Skipped) {
        Write-Host "  - $item"
    }
    Write-Host ""
}
