# UK Tax Automation System — Schemas

## 1. Purpose

This document defines the initial data schemas for the UK Tax Automation System.

The goals of these schemas are:
- deterministic processing
- transparent configuration
- stable imports and exports
- clear review state
- minimal ambiguity between bookkeeping logic and tax logic

The schema set is designed for:
- filesystem-readable YAML/JSON
- SQLite persistence
- predictable validation in Python
- future UI support without redesigning the model

---

## 2. Design Rules

1. **Raw data is preserved**
2. **Normalized data is canonical**
3. **Derived records are reproducible**
4. **Overrides are explicit**
5. **Review state is first-class**
6. **Tax treatment is separated from source ingestion**

---

## 3. Schema Inventory

Core schema groups:

- entity configuration
- counterparty rules
- tax profile
- raw transactions
- normalized transactions
- documents
- document extractions
- match results
- ledger entries
- VAT entries
- director loan entries
- dividend entries
- review cases
- filing obligations
- signals
- export runs
- override logs

---

## 4. Entity Configuration Schemas

## 4.1 `entity.yaml`

Purpose:
Defines the legal and operational profile of the business.

```yaml
entity:
  legal_name: "443 Cyber Consulting Ltd"
  trading_name: "443 Cyber Consulting"
  company_number: "12345678"
  utr: "1234567890"
  vat_number: "GB123456789"
  country: "UK"
  base_currency: "GBP"
  incorporation_date: "2024-01-15"
  accounting_reference_date: "2026-03-31"
  entity_type: "private_limited_company"
  vat_registered: true
  payroll_enabled: false
  companies_house_filing_required: true
  corporation_tax_required: true

contacts:
  director_names:
    - "Chris Ince"
  accountant_name: "Example Accountant Ltd"
  accountant_email: "accounts@example.com"

systems:
  primary_email_provider: "microsoft_365"
  accounting_basis: "accrual"
  storage_mode: "local_first"
```

### Field notes
- `entity_type`: initially restricted to `private_limited_company`
- `accounting_reference_date`: used to drive year-end workflows
- `accounting_basis`: `accrual` or `cash` where relevant to workflows, but VAT basis should be controlled separately in tax profile

---

## 4.2 `tax-profile.yaml`

Purpose:
Defines tax-specific operating rules.

```yaml
tax_profile:
  vat:
    enabled: true
    scheme: "standard"
    basis: "invoice"
    stagger_group: "monthly_default"
    return_frequency: "quarterly"
    partial_exemption: false
    flat_rate_scheme: false

  corporation_tax:
    enabled: true
    payment_workflow_enabled: true
    filing_workflow_enabled: true

  payroll:
    enabled: false
    pay_frequency: "monthly"

  director:
    salary_model: "minimal_salary_plus_dividends"
    director_loan_tracking_enabled: true
    dividend_tracking_enabled: true
```

### Controlled values
- `scheme`: `standard`, `flat_rate`, `cash_accounting`, `other`
- `basis`: `invoice`, `cash`
- `return_frequency`: `quarterly`, `monthly`, `annual`

---

## 4.3 `counterparties.yaml`

Purpose:
Stores reusable vendor/client/counterparty rules.

```yaml
counterparties:
  - counterparty_id: "cp_adobe"
    display_name: "Adobe"
    aliases:
      - "ADOBE"
      - "Adobe Systems"
    type: "supplier"
    default_category: "software_subscriptions"
    default_vat_treatment: "standard_input"
    evidence_required: "invoice_or_receipt"
    auto_match_enabled: true
    notes: "Recurring monthly subscription"

  - counterparty_id: "cp_patronusec"
    display_name: "Patronusec"
    aliases:
      - "PATRONUSEC"
    type: "client"
    default_category: "sales_income"
    default_vat_treatment: "standard_output"
    evidence_required: "sales_invoice"
    auto_match_enabled: true
```

### Required fields
- `counterparty_id`
- `display_name`
- `type`

### Optional rule fields
- `default_category`
- `default_vat_treatment`
- `evidence_required`
- `auto_match_enabled`
- `notes`

---

## 5. Transaction Schemas

## 5.1 Raw transaction schema

Purpose:
Captures imported transactions exactly as sourced.

Recommended JSON shape:

```json
{
  "raw_transaction_id": "raw_txn_000001",
  "source_system": "csv_revolut",
  "source_file": "01-intake/bank-statements/revolut/2026-04.csv",
  "source_hash": "sha256:abc123",
  "imported_at": "2026-04-19T18:00:00Z",
  "record_index": 42,
  "raw_payload": {
    "Date completed": "2026-04-14",
    "Description": "Adobe",
    "Amount": "-49.94",
    "Currency": "GBP",
    "Reference": "INV-123"
  }
}
```

### Rules
- `raw_payload` is never modified
- every raw record must keep `source_file` and `source_hash`
- imported timestamps must be machine-generated

---

## 5.2 Normalized transaction schema

Purpose:
Provides canonical transaction structure for the engine.

```yaml
normalized_transaction:
  transaction_id: "txn_2026_000001"
  raw_transaction_id: "raw_txn_000001"
  source_account_id: "revolut_gbp_main"
  source_account_type: "bank"
  booking_date: "2026-04-14"
  value_date: "2026-04-14"
  amount: -49.94
  currency: "GBP"
  direction: "outflow"
  counterparty_name: "Adobe"
  reference: "INV-123"
  description: "Adobe subscription"
  balance_after: 10234.19
  import_fingerprint: "fp_abc123"
  period_key: "2026-Q2"
  status: "active"
```

### Required fields
- `transaction_id`
- `raw_transaction_id`
- `source_account_id`
- `booking_date`
- `amount`
- `currency`
- `direction`

### Controlled values
- `direction`: `inflow`, `outflow`, `neutral`
- `status`: `active`, `reversed`, `duplicate`, `ignored`

---

## 6. Document Schemas

## 6.1 Document metadata schema

Purpose:
Tracks documents independently from extraction results.

```yaml
document:
  document_id: "doc_2026_000221"
  source_path: "01-intake/receipts/adobe-apr-2026.pdf"
  source_hash: "sha256:def456"
  source_type: "file_import"
  original_filename: "adobe-apr-2026.pdf"
  media_type: "application/pdf"
  imported_at: "2026-04-19T18:05:00Z"
  document_class: "purchase_invoice"
  language: "en"
  page_count: 1
  ocr_required: false
  status: "active"
```

### Controlled values
- `source_type`: `file_import`, `email_attachment`, `manual_upload`, `api_sync`
- `document_class`: `purchase_invoice`, `sales_invoice`, `receipt`, `statement`, `hmrc_notice`, `payroll_record`, `correspondence`, `unknown`

---

## 6.2 Document extraction schema

Purpose:
Stores extracted business fields and confidence.

```yaml
document_extraction:
  extraction_id: "ext_2026_000221"
  document_id: "doc_2026_000221"
  extractor_version: "invoice_fields_v1"
  extracted_at: "2026-04-19T18:05:12Z"
  supplier_name: "Adobe"
  customer_name: "443 Cyber Consulting Ltd"
  invoice_number: "A-104992"
  invoice_date: "2026-04-14"
  tax_point_date: "2026-04-14"
  due_date: "2026-04-14"
  net_amount: 41.62
  vat_amount: 8.32
  gross_amount: 49.94
  currency: "GBP"
  vat_number: "GB123456789"
  vat_rate_detected: 20.0
  confidence_overall: 0.96
  confidence_fields:
    supplier_name: 0.98
    invoice_number: 0.94
    invoice_date: 0.97
    gross_amount: 0.99
  extracted_text_path: "02-normalized/extracted-fields/doc_2026_000221.txt"
  review_required: false
```

### Rules
- extraction confidence must be field-level where possible
- missing values should be omitted or set explicitly to null
- extraction output must not directly decide tax treatment

---

## 7. Matching Schemas

## 7.1 Match result schema

Purpose:
Stores document-to-transaction matching outputs.

```yaml
match_result:
  match_id: "match_2026_000221"
  transaction_id: "txn_2026_000001"
  document_id: "doc_2026_000221"
  match_type: "one_to_one"
  confidence: 0.97
  status: "matched"
  reason_codes:
    - "amount_exact"
    - "date_within_window"
    - "supplier_alias_match"
    - "reference_match"
  matched_at: "2026-04-19T18:06:00Z"
  review_required: false
  manual_override: false
```

### Controlled values
- `match_type`: `one_to_one`, `one_to_many`, `many_to_one`, `suggested_only`
- `status`: `matched`, `suggested`, `rejected`, `unresolved`

---

## 8. Categorisation and Ledger Schemas

## 8.1 Ledger entry schema

Purpose:
Represents the bookkeeping and tax interpretation of a transaction.

```yaml
ledger_entry:
  ledger_entry_id: "led_2026_000001"
  transaction_id: "txn_2026_000001"
  document_id: "doc_2026_000221"
  category: "software_subscriptions"
  category_source: "counterparty_rule"
  tax_treatment: "allowable_business_expense"
  vat_treatment: "standard_input"
  evidence_status: "sufficient"
  review_status: "not_required"
  disallowable_flag: false
  capital_asset_flag: false
  payroll_flag: false
  director_loan_flag: false
  created_at: "2026-04-19T18:07:00Z"
  updated_at: "2026-04-19T18:07:00Z"
```

### Controlled values
- `category_source`: `override`, `counterparty_rule`, `keyword_rule`, `heuristic`, `ai_suggestion`, `manual_review`
- `tax_treatment`: `allowable_business_expense`, `disallowable`, `capital`, `sales_income`, `director_loan`, `dividend`, `payroll`, `tax_payment`, `unknown`
- `evidence_status`: `sufficient`, `partial`, `missing`, `not_required`
- `review_status`: `not_required`, `required`, `completed`

---

## 8.2 VAT entry schema

Purpose:
Captures VAT-specific outcome for a ledger item.

```yaml
vat_entry:
  vat_entry_id: "vat_2026_000001"
  ledger_entry_id: "led_2026_000001"
  vat_period_key: "2026-Q2"
  vat_treatment: "standard_input"
  vat_code: "I20"
  net_amount: 41.62
  vat_amount: 8.32
  gross_amount: 49.94
  recoverable_flag: true
  reverse_charge_flag: false
  box_mapping:
    - "box4"
    - "box7"
  review_required: false
```

### Controlled values
- `vat_treatment`: `standard_input`, `standard_output`, `zero_rated`, `exempt`, `outside_scope`, `reverse_charge_services`, `reverse_charge_goods`, `no_vat_evidence`, `mixed_review`
- `vat_code`: implementation-defined internal code

---

## 9. Director and Dividend Schemas

## 9.1 Director loan entry schema

```yaml
director_loan_entry:
  director_loan_entry_id: "dla_2026_000004"
  transaction_id: "txn_2026_000054"
  director_name: "Chris Ince"
  movement_type: "director_paid_company_expense"
  amount: 120.00
  currency: "GBP"
  effective_date: "2026-04-12"
  notes: "Director paid software renewal personally"
  review_required: true
```

### Controlled values
- `movement_type`: `director_paid_company_expense`, `company_paid_director_personal`, `loan_to_director`, `loan_from_director`, `repayment_to_director`, `repayment_from_director`, `unclear`

---

## 9.2 Dividend entry schema

```yaml
dividend_entry:
  dividend_entry_id: "div_2026_000002"
  declaration_date: "2026-01-15"
  payment_date: "2026-01-20"
  shareholder_name: "Chris Ince"
  amount: 1500.00
  currency: "GBP"
  supporting_document_id: "doc_2026_000455"
  status: "recorded"
```

### Controlled values
- `status`: `draft`, `recorded`, `paid`, `cancelled`

---

## 10. Review and Workflow Schemas

## 10.1 Review case schema

Purpose:
Captures any ambiguity or action that requires human review.

```yaml
review_case:
  review_case_id: "rev_2026_000101"
  entity_type: "transaction"
  entity_id: "txn_2026_000001"
  severity: "medium"
  issue_type: "missing_vat_invoice"
  title: "Adobe transaction requires VAT evidence confirmation"
  description: "Receipt found but VAT invoice quality needs review."
  suggested_action: "Confirm invoice is valid for VAT recovery."
  created_at: "2026-04-19T18:10:00Z"
  status: "open"
  owner: "user"
  resolution_notes: null
  resolved_at: null
```

### Controlled values
- `entity_type`: `transaction`, `document`, `match`, `vat_entry`, `director_loan`, `filing`, `system`
- `severity`: `low`, `medium`, `high`, `critical`
- `issue_type`: implementation enum
- `status`: `open`, `in_progress`, `resolved`, `dismissed`

---

## 10.2 Filing obligation schema

```yaml
filing_obligation:
  obligation_id: "obl_vat_2026_q2"
  obligation_type: "vat_return"
  period_key: "2026-Q2"
  due_date: "2026-08-07"
  status: "open"
  source: "calculated"
  submitted_at: null
  reference: null
```

### Controlled values
- `obligation_type`: `vat_return`, `corporation_tax_payment`, `corporation_tax_return`, `companies_house_accounts`, `fps`, `eps`, `confirmation_statement`
- `status`: `open`, `due_soon`, `submitted`, `paid`, `overdue`, `cancelled`

---

## 10.3 Signal schema

Signals are lightweight, append-only events for warnings and operational state.

```json
{
  "signal_id": "sig_2026_000900",
  "created_at": "2026-04-19T18:11:00Z",
  "severity": "medium",
  "signal_type": "unmatched_transaction",
  "entity_type": "transaction",
  "entity_id": "txn_2026_000888",
  "message": "Transaction remains unmatched after sync run",
  "run_id": "sync_2026_04_19_001"
}
```

---

## 10.4 Override log schema

```yaml
override_log:
  override_id: "ovr_2026_000031"
  entity_type: "ledger_entry"
  entity_id: "led_2026_000001"
  field_name: "category"
  old_value: "unknown"
  new_value: "software_subscriptions"
  changed_by: "user"
  reason: "Reviewed supplier history and invoice"
  changed_at: "2026-04-19T18:12:00Z"
```

---

## 10.5 Export run schema

```yaml
export_run:
  export_run_id: "exp_2026_000010"
  export_type: "vat_pack"
  period_key: "2026-Q2"
  started_at: "2026-04-19T18:15:00Z"
  completed_at: "2026-04-19T18:15:08Z"
  status: "completed"
  output_paths:
    - "05-deliverables/vat/2026-Q2/vat-pack.md"
    - "05-deliverables/vat/2026-Q2/vat-summary.csv"
  warnings_count: 2
```

---

## 11. Suggested SQLite Table Mapping

| Filesystem / logical schema | SQLite table |
|---|---|
| entity config | `entity_profile` |
| counterparties | `counterparty` |
| raw transactions | `raw_transaction` |
| normalized transactions | `normalized_transaction` |
| documents | `document` |
| document extractions | `document_extraction` |
| match results | `match_result` |
| ledger entries | `ledger_entry` |
| VAT entries | `vat_entry` |
| director loan entries | `director_loan_entry` |
| dividend entries | `dividend_entry` |
| review cases | `review_case` |
| obligations | `filing_obligation` |
| signals | `signal` |
| overrides | `override_log` |
| exports | `export_run` |

---

## 12. Validation Rules

Minimum validation set:

1. `transaction_id` must be unique
2. `document_id` must be unique
3. `match_result` must reference valid transaction and document
4. `ledger_entry` must reference a valid transaction
5. `vat_entry` must reference a valid ledger entry
6. `gross_amount = net_amount + vat_amount` within configured tolerance where all fields exist
7. `review_case.status` transitions must be valid
8. `override_log` entries must preserve old and new values
9. `filing_obligation.due_date` must be a valid ISO date
10. any recoverable input VAT requires evidence state other than `missing`

---

## 13. Recommended Enumerations

Recommended initial category enum:
- sales_income
- software_subscriptions
- professional_fees
- travel
- accommodation
- meals
- bank_charges
- office_costs
- hardware
- capital_asset_purchase
- training
- insurance
- subscriptions
- tax_payment
- payroll
- dividends
- director_loan
- unknown

Recommended initial review issue enum:
- missing_vat_invoice
- duplicate_transaction
- duplicate_document
- unmatched_transaction
- unmatched_document
- ambiguous_counterparty
- possible_director_loan
- possible_disallowable_expense
- foreign_vat_review
- reverse_charge_review
- filing_deadline_approaching

---

## 14. Schema Versioning

Every major schema-controlled file should optionally include a version block.

Example:

```yaml
schema:
  name: "ledger_entry"
  version: "1.0"
```

Benefits:
- easier migrations
- safer parser upgrades
- cleaner long-term compatibility

---

## 15. Summary

These schemas are deliberately conservative.

They are designed to:
- keep ingestion and tax logic separate
- make review state explicit
- support deterministic reruns
- work cleanly with both CLI and future UI
- avoid premature complexity while still covering real UK bookkeeping and VAT workflows
