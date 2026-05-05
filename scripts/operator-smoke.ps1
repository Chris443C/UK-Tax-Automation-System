param(
    [string]$WorkspacePath,
    [string]$DbPath
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $repoRoot

function Invoke-Python {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$Arguments,
        [switch]$Json
    )

    $output = & python @Arguments 2>&1
    $exitCode = $LASTEXITCODE
    if ($exitCode -ne 0) {
        throw "Command failed: python $($Arguments -join ' ')`n$($output -join "`n")"
    }

    $text = $output -join "`n"
    if ($Json) {
        return $text | ConvertFrom-Json
    }
    return $text
}

if ([string]::IsNullOrWhiteSpace($WorkspacePath)) {
    $WorkspacePath = Join-Path ([System.IO.Path]::GetTempPath()) ("uk-accounting-smoke-" + [Guid]::NewGuid().ToString("N"))
}

$workspace = [System.IO.Path]::GetFullPath($WorkspacePath)
New-Item -ItemType Directory -Path $workspace -Force | Out-Null

if ([string]::IsNullOrWhiteSpace($DbPath)) {
    $DbPath = Join-Path $workspace "data/app.db"
}
$dbPath = [System.IO.Path]::GetFullPath($DbPath)

$env:UK_ACCOUNTING_WORKSPACE = $workspace
$env:UK_ACCOUNTING_DB_PATH = $dbPath
$sourcePath = Join-Path $repoRoot "src"
if ([string]::IsNullOrWhiteSpace($env:PYTHONPATH)) {
    $env:PYTHONPATH = $sourcePath
} else {
    $env:PYTHONPATH = "$sourcePath$([System.IO.Path]::PathSeparator)$($env:PYTHONPATH)"
}

$csvFixture = Join-Path $repoRoot "tests/fixtures/sample.csv"
$fixtureDocumentRoot = Join-Path $repoRoot "tests/fixtures/documents"
if (-not (Test-Path $csvFixture)) {
    throw "Missing CSV fixture: $csvFixture"
}
if (-not (Test-Path $fixtureDocumentRoot)) {
    throw "Missing document fixture directory: $fixtureDocumentRoot"
}

$intakeDir = Join-Path $workspace "01-intake"
New-Item -ItemType Directory -Path $intakeDir -Force | Out-Null
Copy-Item -Path (Join-Path $fixtureDocumentRoot "*") -Destination $intakeDir -Force

Invoke-Python -Arguments @("migrations/migrate.py") | Out-Null

$importPayload = Invoke-Python -Json -Arguments @(
    "-m",
    "uk_accounting",
    "import-csv",
    $csvFixture,
    "--booking-date",
    "Date",
    "--amount",
    "Amount",
    "--currency",
    "Currency",
    "--description",
    "Description",
    "--reference",
    "Reference",
    "--counterparty-name",
    "Counterparty"
)
$intakePayload = Invoke-Python -Json -Arguments @("-m", "uk_accounting", "intake-documents", "--intake-dir", $intakeDir)
$matchPayload = Invoke-Python -Json -Arguments @("-m", "uk_accounting", "match-documents")
$unmatchedTransactionsPayload = Invoke-Python -Json -Arguments @("-m", "uk_accounting", "list-unmatched-transactions")
$unmatchedDocumentsPayload = Invoke-Python -Json -Arguments @("-m", "uk_accounting", "list-unmatched-documents")
$categorisePayload = Invoke-Python -Json -Arguments @("-m", "uk_accounting", "categorise-vat")
$vatSummaryPayload = Invoke-Python -Json -Arguments @("-m", "uk_accounting", "vat-summary")
$exportOutputDir = Join-Path $workspace "05-deliverables/exports"
$exportPayload = Invoke-Python -Json -Arguments @("-m", "uk_accounting", "export-pack", "--output-dir", $exportOutputDir)

if ($importPayload.normalized_inserted -ne 2) {
    throw "Unexpected imported row count. Expected 2, got $($importPayload.normalized_inserted)."
}
if ($intakePayload.registered -ne 2) {
    throw "Unexpected registered document count. Expected 2, got $($intakePayload.registered)."
}
if ($matchPayload.documents_scored -ne 2 -or $matchPayload.transactions_scored -ne 2) {
    throw "Unexpected matching scope counts."
}
if ($matchPayload.matched -ne 0 -or $matchPayload.suggested -ne 0 -or $matchPayload.unresolved -ne 0) {
    throw "Unexpected matching result counts for deterministic synthetic fixtures."
}
if ($unmatchedTransactionsPayload.count -ne 2) {
    throw "Unexpected unmatched transaction count. Expected 2, got $($unmatchedTransactionsPayload.count)."
}
if ($unmatchedDocumentsPayload.count -ne 2) {
    throw "Unexpected unmatched document count. Expected 2, got $($unmatchedDocumentsPayload.count)."
}
if ($categorisePayload.transactions_processed -ne 2) {
    throw "Unexpected categorised transaction count. Expected 2, got $($categorisePayload.transactions_processed)."
}
if ($vatSummaryPayload.count -lt 1) {
    throw "VAT summary must contain at least one row."
}

$requiredOutputKeys = @("transactions_csv", "vat_pack", "accountant_pack", "financial_overview", "unresolved_items")
foreach ($key in $requiredOutputKeys) {
    $pathValue = $exportPayload.outputs.$key
    if ([string]::IsNullOrWhiteSpace($pathValue) -or -not (Test-Path $pathValue)) {
        throw "Missing expected export output: $key"
    }
}

$summary = [ordered]@{
    workspace = $workspace
    db_path = $dbPath
    expected_signals = [ordered]@{
        imported_transactions = 2
        registered_documents = 2
        matched_count = 0
        unmatched_transactions = 2
        unmatched_documents = 2
    }
    commands = [ordered]@{
        import_csv = $importPayload
        intake_documents = $intakePayload
        match_documents = $matchPayload
        unmatched_transactions = $unmatchedTransactionsPayload
        unmatched_documents = $unmatchedDocumentsPayload
        categorise_vat = $categorisePayload
        vat_summary = $vatSummaryPayload
        export_pack = $exportPayload
    }
}

$summaryPath = Join-Path $workspace "05-deliverables/smoke_summary.json"
New-Item -ItemType Directory -Path (Split-Path -Parent $summaryPath) -Force | Out-Null
$summary | ConvertTo-Json -Depth 10 | Set-Content -Path $summaryPath -Encoding utf8
$summary["outputs"] = [ordered]@{
    summary_path = $summaryPath
}

$summary | ConvertTo-Json -Depth 10
