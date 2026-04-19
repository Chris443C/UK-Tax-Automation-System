# Create Accounting Data Folders
$folders = @(
    "00-entity",
    "01-intake/bank-statements",
    "01-intake/invoices-in",
    "01-intake/invoices-out",
    "01-intake/receipts",
    "01-intake/correspondence",
    "02-normalized",
    "03-ledger",
    "04-status",
    "05-deliverables/exports",
    "05-deliverables/vat",
    "05-deliverables/year-end",
    "06-knowledge-base/atoms",
    "06-knowledge-base/wiki",
    ".planning",
    "cli",
    "src/engine/ingestion",
    "src/engine/tax_logic",
    "src/integrations",
    "src/models",
    "src/utils",
    "ui",
    "tests"
)

foreach ($folder in $folders) {
    New-Item -Path $folder -ItemType Directory -Force
}

# Create Placeholder Python files
New-Item -Path "cli/main.py" -ItemType File -Force
New-Item -Path "cli/__init__.py" -ItemType File -Force
New-Item -Path "src/engine/__init__.py" -ItemType File -Force
New-Item -Path "src/engine/matching.py" -ItemType File -Force
New-Item -Path "src/engine/reconciler.py" -ItemType File -Force

# Create Project Configuration Files
$envExample = @"
HMRC_CLIENT_ID=your_id_here
HMRC_CLIENT_SECRET=your_secret_here
IMAP_SERVER=imap.gmail.com
IMAP_USER=your_email@gmail.com
IMAP_PASS=your_app_password
"@
$envExample | Out-File -FilePath ".env.example" -Encoding utf8

$pyProject = @"
[project]
name = "uk-accounting-tool"
version = "0.1.0"
dependencies = [
    "pandas",
    "pydantic",
    "pyyaml",
    "python-dotenv",
    "pdfplumber",
    "httpx"
]
"@
$pyProject | Out-File -FilePath "pyproject.toml" -Encoding utf8

Write-Host "✅ UK Accounting Tool directory structure created successfully!" -ForegroundColor Green