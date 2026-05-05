param(
    [string]$WorkspacePath,
    [switch]$EnableSandboxSmoke
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $repoRoot

if (-not $EnableSandboxSmoke -and $env:UK_ACCOUNTING_ENABLE_SANDBOX_SMOKE -ne "1") {
    throw "Sandbox smoke is disabled. Re-run with -EnableSandboxSmoke or set UK_ACCOUNTING_ENABLE_SANDBOX_SMOKE=1."
}

function Invoke-PythonJson {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$Arguments
    )
    $output = & python @Arguments 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed: python $($Arguments -join ' ')`n$($output -join '`n')"
    }
    return ($output -join "`n") | ConvertFrom-Json
}

if ([string]::IsNullOrWhiteSpace($WorkspacePath)) {
    $WorkspacePath = Join-Path ([System.IO.Path]::GetTempPath()) ("uk-accounting-sandbox-smoke-" + [Guid]::NewGuid().ToString("N"))
}
$workspace = [System.IO.Path]::GetFullPath($WorkspacePath)
New-Item -ItemType Directory -Path $workspace -Force | Out-Null

$dbPath = Join-Path $workspace "data/app.db"

$env:UK_ACCOUNTING_WORKSPACE = $workspace
$env:UK_ACCOUNTING_DB_PATH = $dbPath
$env:PYTHONPATH = (Join-Path $repoRoot "src")

$env:UK_ACCOUNTING_HMRC_MODE = "sandbox"
$env:UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_ID = "sandbox-client-id"
$env:UK_ACCOUNTING_HMRC_SANDBOX_CLIENT_SECRET = "sandbox-client-secret"
$env:UK_ACCOUNTING_OPEN_BANKING_MODE = "sandbox"
$env:UK_ACCOUNTING_OPEN_BANKING_SANDBOX_CLIENT_ID = "ob-sandbox-client-id"
$env:UK_ACCOUNTING_OPEN_BANKING_SANDBOX_CLIENT_SECRET = "ob-sandbox-client-secret"

& python migrations/migrate.py | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Migration command failed."
}

$hmrcSync = Invoke-PythonJson -Arguments @("-m", "uk_accounting", "hmrc-vat-sync", "--mode", "sandbox")
$hmrcDryRun = Invoke-PythonJson -Arguments @(
    "-m",
    "uk_accounting",
    "hmrc-vat-submit",
    "--obligation-id",
    "hmrc-q1-2026",
    "--submitted-by",
    "smoke_runner",
    "--confirm",
    "--mode",
    "sandbox"
)
$obStatus = Invoke-PythonJson -Arguments @("-m", "uk_accounting", "automation-open-banking-status")
$obImport = Invoke-PythonJson -Arguments @("-m", "uk_accounting", "automation-open-banking-import", "--mode", "sandbox")
$integrationDashboard = Invoke-PythonJson -Arguments @("-m", "uk_accounting", "dashboard-integrations")

if ($hmrcSync.obligations_synced -ne 2) {
    throw "Expected 2 synced HMRC obligations."
}
if ($hmrcDryRun.submitted -ne $false -or $hmrcDryRun.dry_run -ne $true) {
    throw "Expected HMRC sandbox submission dry-run."
}
if ($obImport.normalized_inserted -ne 2) {
    throw "Expected 2 imported Open Banking transactions."
}

$summary = [ordered]@{
    workspace = $workspace
    db_path = $dbPath
    hmrc_sync = $hmrcSync
    hmrc_dry_run = $hmrcDryRun
    open_banking_status = $obStatus
    open_banking_import = $obImport
    integration_dashboard = $integrationDashboard
    expected = [ordered]@{
        hmrc_obligations_synced = 2
        hmrc_dry_run = $true
        open_banking_normalized_inserted = 2
    }
}

$summaryPath = Join-Path $workspace "05-deliverables/sandbox_integration_smoke_summary.json"
New-Item -ItemType Directory -Path (Split-Path -Parent $summaryPath) -Force | Out-Null
$summary | ConvertTo-Json -Depth 10 | Set-Content -Path $summaryPath -Encoding utf8
$summary["summary_path"] = $summaryPath

$summary | ConvertTo-Json -Depth 10
