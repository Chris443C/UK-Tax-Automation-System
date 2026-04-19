# UK Tax Automation System — Architecture

## 1. Overview

This system is designed as a **local-first, deterministic finance automation platform** for UK small limited companies.

The architecture uses:
- a Python core engine for ingestion, parsing, matching, reconciliation, and tax logic
- a filesystem-first document model for transparency and portability
- SQLite for indexed operational state
- an optional .NET 8 Razor Pages UI for review workflows and dashboards

The design goal is to keep the financial logic explainable, reproducible, and inspectable.

---

## 2. Architectural Principles

1. **Deterministic calculations**  
   Financial outputs must be code-driven and reproducible.

2. **Filesystem-first transparency**  
   Raw data, configs, outputs, and evidence should remain visible and portable.

3. **Evidence-linked workflow**  
   Each key result should be linked back to source artefacts and rules.

4. **Loose coupling**  
   The UI, ingestion, matching, and reporting layers should remain modular.

5. **Reviewable automation**  
   Automation should accelerate work, not hide judgement calls.

---

## 3. High-Level Component Model

```text
                        ┌─────────────────────────┐
                        │      User / Operator    │
                        └────────────┬────────────┘
                                     │
                   ┌─────────────────┼─────────────────┐
                   │                                   │
                   ▼                                   ▼
        ┌─────────────────────┐             ┌─────────────────────┐
        │       CLI Layer     │             │   Optional Web UI   │
        │  python -m ...      │             │  .NET Razor Pages   │
        └──────────┬──────────┘             └──────────┬──────────┘
                   │                                   │
                   └─────────────────┬─────────────────┘
                                     ▼
                        ┌─────────────────────────┐
                        │   Application Services  │
                        │ sync / query / export   │
                        └────────────┬────────────┘
                                     ▼
 ┌──────────────────────────────────────────────────────────────────────┐
 │                            Core Engine                              │
 │ ingestion │ extraction │ matching │ categorisation │ VAT │ exports │
 └──────────────────────────────────────────────────────────────────────┘
                  │                      │                      │
                  ▼                      ▼                      ▼
      ┌───────────────────┐   ┌───────────────────┐   ┌───────────────────┐
      │ Filesystem Store  │   │ SQLite Index DB   │   │ Knowledge Base    │
      │ YAML/JSONL/MD/PDF │   │ operational state │   │ HMRC + internal   │
      └───────────────────┘   └───────────────────┘   └───────────────────┘
```

---

## 4. Primary Components

### 4.1 CLI Layer
The CLI is the first operational interface and should remain a first-class surface.

Example commands:

```bash
python -m uk_accounting sync transactions
python -m uk_accounting sync documents
python -m uk_accounting query vat --period 2026-Q2
python -m uk_accounting export accountant-pack --year 2025-2026
```

Responsibilities:
- trigger sync workflows
- run queries
- generate exports
- run hygiene checks
- support automation and scheduled execution

---

### 4.2 Optional Web UI
The UI is primarily for:
- review queue management
- dashboards
- manual overrides
- signals and tasks
- export browsing

Recommended stack:
- .NET 8
- Razor Pages
- server-rendered views
- lightweight API or process bridge to Python core

The UI should not duplicate tax logic. It should call the Python engine or consume generated state.

---

### 4.3 Application Services Layer
This layer coordinates system workflows and provides a stable orchestration boundary.

Responsibilities:
- sync jobs
- query services
- export services
- review queue services
- state transitions
- validation and audit logging

Suggested services:
- `EntityService`
- `IngestionService`
- `NormalizationService`
- `MatchingService`
- `CategorizationService`
- `VatService`
- `ReconciliationService`
- `ExportService`
- `ReviewService`
- `DeadlineService`

---

## 5. Core Engine Modules

### 5.1 Ingestion Module
Responsibilities:
- import CSV bank/card data
- import files from intake folders
- import email attachments
- fingerprint and deduplicate source artefacts

Inputs:
- CSV files
- PDFs
- images
- email attachments
- structured configs

Outputs:
- raw transactions
- raw documents
- import logs
- checksum metadata

---

### 5.2 Document Extraction Module
Responsibilities:
- parse PDF text
- OCR image receipts where necessary
- extract invoice fields
- assign extraction confidence
- preserve original source linkage

Outputs:
- extracted supplier
- invoice date
- gross/net/VAT
- VAT number if present
- invoice number
- due date
- extracted text body

---

### 5.3 Normalization Module
Responsibilities:
- map heterogeneous source data to canonical schemas
- standardize dates, currency fields, descriptions, and amounts
- assign stable record identifiers
- prepare records for matching and downstream processing

Canonical entities:
- normalized transaction
- normalized document
- extracted document fields
- normalized counterparty

---

### 5.4 Matching Engine
Responsibilities:
- link documents to transactions
- support one-to-one and some one-to-many matching scenarios
- provide deterministic match scoring
- log reason codes and confidence

Inputs:
- normalized transactions
- extracted document fields
- counterparty rules

Matching methods:
- exact amount
- amount tolerance rules where allowed
- date window proximity
- invoice/reference number detection
- vendor name similarity
- payment method heuristics

Outputs:
- match result
- confidence score
- reason codes
- status: matched / suggested / unresolved

---

### 5.5 Categorisation Engine
Responsibilities:
- assign bookkeeping categories
- assign VAT treatment
- flag disallowable or uncertain items
- distinguish rules from suggestions

Decision hierarchy:
1. explicit override
2. vendor rule
3. keyword rule
4. amount/pattern heuristic
5. optional AI suggestion
6. unresolved review case

Outputs:
- category
- VAT treatment
- tax flags
- evidence completeness flag
- review requirement flag

---

### 5.6 VAT Engine
Responsibilities:
- determine output VAT on sales
- determine input VAT recoverability on purchases
- support UK VAT treatments
- generate VAT summaries and drilldown outputs

Supported VAT types:
- standard-rated
- zero-rated
- exempt
- outside scope
- reverse charge
- no VAT shown
- mixed / needs review

Outputs:
- VAT register entries
- period totals
- exception reports
- draft return summaries
- missing VAT evidence report

---

### 5.7 Reconciliation Engine
Responsibilities:
- reconcile imported transaction totals
- identify unmatched records
- identify duplicate evidence
- identify missing periods or missing statements
- monitor ledger consistency

Outputs:
- reconciliation status by period
- unmatched items list
- duplicate warnings
- missing data signals

---

### 5.8 Reporting and Export Module
Responsibilities:
- generate accountant packs
- generate VAT packs
- generate financial overview outputs
- produce CSV and Markdown deliverables

Output formats:
- Markdown
- CSV
- JSON
- optional HTML/PDF later

---

### 5.9 Review and Signals Module
Responsibilities:
- track unresolved cases
- track deadlines and filing states
- manage open questions
- maintain audit trail of overrides and review actions

Examples:
- missing VAT invoice
- foreign supplier ambiguity
- possible director loan movement
- duplicate transaction
- invoice extracted but not matched

---

## 6. Filesystem Structure

```text
uk-accounting/
├─ 00-entity/
│  ├─ entity.yaml
│  ├─ counterparties.yaml
│  └─ tax-profile.yaml
├─ 01-intake/
│  ├─ bank-statements/
│  ├─ invoices-in/
│  ├─ invoices-out/
│  ├─ receipts/
│  ├─ payroll/
│  ├─ hmrc/
│  └─ correspondence/
├─ 02-normalized/
│  ├─ transactions/
│  ├─ documents/
│  ├─ extracted-fields/
│  └─ matches/
├─ 03-ledger/
│  ├─ transaction-register.yaml
│  ├─ invoice-register.yaml
│  ├─ vat-register.yaml
│  ├─ director-loan-account.yaml
│  ├─ dividend-register.yaml
│  ├─ fixed-assets.yaml
│  └─ journal-overrides.yaml
├─ 04-status/
│  ├─ reconciliation-status.yaml
│  ├─ filing-status.yaml
│  ├─ review-queue.yaml
│  ├─ deadlines.yaml
│  ├─ signals.jsonl
│  └─ sync-log.yaml
├─ 05-deliverables/
│  ├─ exports/
│  ├─ vat/
│  ├─ year-end/
│  ├─ payroll/
│  ├─ accountant-pack/
│  └─ financial-overview.md
├─ 06-knowledge-base/
│  ├─ atoms/
│  ├─ wiki/
│  ├─ hmrc-guidance/
│  └─ internal-rules/
└─ .planning/
```

This structure is intentionally:
- inspectable
- repo-friendly
- easy to back up
- easy to diff
- easy to automate

---

## 7. SQLite Data Layer

SQLite is used for indexed operational state, not as the only source of truth.

### 7.1 Why SQLite
- lightweight
- portable
- easy local setup
- fast enough for this scale
- simple to back up

### 7.2 Suggested tables
- `entity_profile`
- `counterparty`
- `raw_transaction`
- `normalized_transaction`
- `document`
- `document_extraction`
- `match_result`
- `ledger_entry`
- `vat_entry`
- `director_loan_entry`
- `dividend_entry`
- `review_case`
- `signal`
- `override_log`
- `filing_obligation`
- `export_run`

### 7.3 Data ownership model
- filesystem owns raw source artefacts and key config
- SQLite owns fast lookup, indexing, query support, and operational state
- generated Markdown/CSV files are treated as reproducible outputs

---

## 8. Data Flow

### 8.1 Sync flow
```text
Raw input → fingerprint → normalize → extract → match → categorise → reconcile → export
```

### 8.2 Detailed flow
1. User drops files into intake folders or triggers email import.
2. Ingestion module fingerprints and registers raw artefacts.
3. Transactions and documents are normalized.
4. Extraction runs against invoices and receipts.
5. Matching links documents to transactions.
6. Categorisation and VAT treatment are assigned.
7. Reconciliation and review signals are generated.
8. Export module produces VAT pack, accountant pack, and summaries.

---

## 9. Suggested Python Package Layout

```text
uk_accounting/
├─ __init__.py
├─ __main__.py
├─ cli/
│  ├─ app.py
│  ├─ commands_sync.py
│  ├─ commands_query.py
│  ├─ commands_export.py
│  └─ commands_hygiene.py
├─ core/
│  ├─ config.py
│  ├─ models.py
│  ├─ schemas.py
│  ├─ validation.py
│  └─ constants.py
├─ ingestion/
│  ├─ csv_import.py
│  ├─ email_import.py
│  ├─ file_scan.py
│  └─ dedupe.py
├─ extraction/
│  ├─ pdf_extract.py
│  ├─ receipt_ocr.py
│  ├─ invoice_fields.py
│  └─ confidence.py
├─ matching/
│  ├─ rules.py
│  ├─ scorer.py
│  └─ linker.py
├─ categorization/
│  ├─ vendor_rules.py
│  ├─ keyword_rules.py
│  ├─ classifier.py
│  └─ overrides.py
├─ tax/
│  ├─ vat.py
│  ├─ corporation_tax_flags.py
│  ├─ payroll_flags.py
│  └─ director_loan.py
├─ reconciliation/
│  ├─ balances.py
│  ├─ anomalies.py
│  └─ completeness.py
├─ exports/
│  ├─ vat_pack.py
│  ├─ accountant_pack.py
│  ├─ overview.py
│  └─ csv_export.py
├─ storage/
│  ├─ sqlite.py
│  ├─ yaml_store.py
│  ├─ jsonl_store.py
│  └─ files.py
└─ services/
   ├─ sync_service.py
   ├─ export_service.py
   ├─ review_service.py
   └─ deadline_service.py
```

---

## 10. Optional .NET UI Architecture

### 10.1 Purpose
The UI is for operational ergonomics, not business logic ownership.

### 10.2 Recommended structure
- Razor Pages front end
- thin controller/page model layer
- local API or background process calls into Python engine
- server-rendered dashboards and review screens

### 10.3 UI feature areas
- dashboard
- review queue
- signals
- entity settings
- counterparties
- filing status
- exports
- audit log view

### 10.4 Integration patterns
Preferred:
- Python CLI or service invoked from .NET
- JSON outputs used by UI pages

Avoid:
- reimplementing VAT logic in C#

---

## 11. Security Architecture

### 11.1 Data protection
- encrypt secrets at rest
- secure mailbox/API tokens
- optional encrypted archive for sensitive evidence
- local-only mode by default

### 11.2 AI safety
- no cloud AI calls by default
- explicit opt-in for AI-backed extraction or suggestions
- prompt/output logs retained if AI is used
- never allow AI to silently overwrite deterministic rules

### 11.3 Auditability
- import logs
- sync logs
- override logs
- export run history
- review decisions

---

## 12. Observability and Logging

The system should log:
- sync runs
- import counts
- extraction failures
- unmatched records
- overrides
- export runs
- validation failures

Suggested log outputs:
- structured JSONL logs
- human-readable sync summaries
- warning-level signals written into `signals.jsonl`

---

## 13. Validation Strategy

### 13.1 Validation categories
- schema validation
- duplicate detection
- date/amount sanity checks
- VAT logic assertions
- required evidence assertions
- export completeness checks

### 13.2 Example validations
- invoice total matches extracted line totals
- transaction cannot be both director loan and expense
- input VAT cannot be treated as recoverable without qualifying evidence flag
- matched document amount must reconcile with transaction amount unless override exists

---

## 14. Extensibility

Future modules should plug into the same architecture without disturbing the core model.

Examples:
- HMRC VAT API connector
- Open Banking connectors
- payroll workflows
- MTD for Income Tax mode
- Companies House filing helpers
- CT600 mapping/export

The architecture should support feature modules through:
- versioned config
- service registration
- clean export interfaces
- stable core schemas

---

## 15. Recommended Initial Build Order

1. entity config and schemas
2. CSV transaction ingestion
3. normalized transaction store
4. document ingestion and extraction
5. matching engine
6. categorisation and VAT rules
7. reconciliation
8. exports
9. dashboard/review UI
10. HMRC integrations

This sequencing gets deterministic value into the product before interface polish.

---

## 16. Architecture Summary

This system should be built as a **deterministic local finance engine with a review layer**, not as an AI agent that improvises accounting decisions.

That means:
- Python owns the logic
- files remain visible
- SQLite accelerates access
- the UI stays thin
- the accountant remains in control of edge-case judgement
