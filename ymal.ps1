# 1. Create 00-entity/entity.yaml
$entityYaml = @"
company:
  name: "Example Tech Ltd"
  registration_number: "12345678"
  utr: "9876543210"
  incorporation_date: "2024-05-12"
  registered_office: "123 Business Way, London, EC1A 1BB"

vat:
  enabled: true
  registration_number: "GB123456789"
  scheme: "Standard" # Options: Standard, FlatRate, CashAccounting
  filing_frequency: "Quarterly"
  stagger_group: 1 # Period ends March, June, Sept, Dec

payroll:
  enabled: false
  paye_reference: "123/AB456"
  accounts_office_reference: "123PQ4567890X"

accounting:
  year_end_day: 31
  year_end_month: 3
  currency: "GBP"
"@
$entityYaml | Out-File -FilePath "00-entity/entity.yaml" -Encoding utf8

# 2. Create 00-entity/counterparties.yaml
$counterpartiesYaml = @"
- id: "aws_uk"
  name: "Amazon Web Services"
  vat_number: "GB705327064"
  default_category: "Software Subscription"
  default_vat_treatment: "Standard" # Standard, Zero, Exempt, ReverseCharge
  is_client: false

- id: "client_acme"
  name: "Acme Corp Ltd"
  default_category: "Consulting Revenue"
  is_client: true
"@
$counterpartiesYaml | Out-File -FilePath "00-entity/counterparties.yaml" -Encoding utf8

# 3. Create 03-ledger/transaction-register.yaml (Initial Empty List)
$transactionYaml = @"
# This file is auto-generated/updated by the sync engine
[]
"@
$transactionYaml | Out-File -FilePath "03-ledger/transaction-register.yaml" -Encoding utf8

# 4. Create 04-status/filing-status.yaml
$filingStatusYaml = @"
vat:
  - period: "2026-Q1"
    deadline: "2026-05-07"
    status: "open"
    filed_date: null
    hmrc_receipt: null

corporation_tax:
  - year_ending: "2026-03-31"
    deadline_payment: "2027-01-01"
    deadline_filing: "2027-03-31"
    status: "open"
"@
$filingStatusYaml | Out-File -FilePath "04-status/filing-status.yaml" -Encoding utf8

# 5. Create 03-ledger/rekening-courant.yaml (Director's Loan Account)
$dlaYaml = @"
# Director's Loan Account Ledger
# Tracks money owed to/from the company
entries: []
"@
$dlaYaml | Out-File -FilePath "03-ledger/rekening-courant.yaml" -Encoding utf8

# 6. Create 04-status/tasks.yaml
$tasksYaml = @"
- id: setup_hmrc_auth
  title: "Configure HMRC MTD Credentials"
  status: "pending"
  priority: "high"
  dependency: null

- id: import_q1_csv
  title: "Import Bank CSV for Jan-Mar"
  status: "pending"
  priority: "medium"
  dependency: null
"@
$tasksYaml | Out-File -FilePath "04-status/tasks.yaml" -Encoding utf8

Write-Host "✅ All YAML configuration skeletons created!" -ForegroundColor Green