# UK Tax Automation System — PRD

## 1. Document Control

- **Product name:** UK Tax Automation System
- **Working title:** `uk-accounting`
- **Version:** v0.1
- **Author:** ChatGPT
- **Target user:** UK director-owned limited company, contractor/consultant profile, optionally VAT-registered, optionally running payroll
- **Primary use case:** Replace ad hoc bookkeeping/admin with a deterministic, evidence-backed accounting and tax operations system that prepares accountant-ready outputs and, where appropriate, supports HMRC digital filing workflows.

---

## 2. Problem Statement

Small UK limited companies often have:
- transactions split across multiple bank accounts and cards
- invoices and receipts scattered across email, PDFs, photos, and cloud storage
- manual VAT and year-end preparation work
- unclear treatment of mixed-use and edge-case expenses
- slow accountant handoffs and repeated back-and-forth on missing evidence

The user wants a local-first, audit-friendly system that:
1. ingests source financial data,
2. reconciles it deterministically,
3. attaches documentary evidence,
4. applies configurable categorisation and tax logic,
5. surfaces uncertainties,
6. generates exports and summaries for the accountant,
7. optionally connects to UK digital filing interfaces where appropriate.

---

## 3. Product Vision

Build a **local-first accounting automation platform** for the UK that acts as an operational copilot for bookkeeping and tax readiness, not as an unbounded AI tax adviser.

The platform should:
- treat source evidence as first-class
- keep calculations deterministic and reproducible
- use AI only where probabilistic judgement is acceptable and reviewable
- maintain a full audit trail
- highlight what it does **not** know
- produce accountant-safe outputs
- support staged evolution from “internal prep tool” to “submission-capable tax software”

---

## 4. Goals

### 4.1 Primary goals
- Ingest UK business financial inputs from bank feeds, CSVs, invoices, receipts, and email.
- Match evidence to transactions automatically where confidence is high.
- Produce a clean transaction ledger with categorisation, VAT treatment, and review flags.
- Generate accountant-ready deliverables for VAT, year-end, and management overview.
- Track obligations, deadlines, filing state, and unresolved issues.
- Preserve all calculations and transformations in deterministic code.

### 4.2 Secondary goals
- Support HMRC MTD VAT integration via API.
- Support UK-specific knowledge base and reasoning for tax treatment.
- Draft accountant clarification packs automatically.
- Add optional Companies House and HMRC year-end filing integration later.

### 4.3 Non-goals
- Replacing a qualified accountant for year-end judgement.
- Fully autonomous filing without review.
- Multi-entity ERP scope in MVP.
- Full double-entry accounting suite replacement in MVP.
- Consumer self-assessment for broad retail use in MVP.

---

## 5. User Profiles

### 5.1 Primary persona
**Director-owner of a UK limited company**
- small consulting/software/security business
- 1 director
- 0–5 active clients
- low transaction volume relative to SMBs
- wants speed, control, explainability, and reduced accountant fees

### 5.2 Secondary personas
- Accountant/bookkeeper receiving structured outputs
- Future: sole trader / landlord MTD for Income Tax user
- Future: payroll admin

---

## 6. UK Tax Scope

### 6.1 MVP scope
MVP will support:

#### Entity types
- UK private limited company
- single legal entity only

#### Taxes/processes
- VAT tracking and VAT return preparation
- Corporation Tax readiness pack
- Companies House year-end accounts readiness pack
- director/shareholder loan account monitoring
- dividend register support
- expense classification and evidence matching
- bookkeeping hygiene and reconciliation

#### Optional in MVP if user enables
- PAYE/RTI evidence tracking and reminder workflow
- CIS ignored initially
- self-assessment ignored initially unless needed for director/dividend summary

### 6.2 Phase 2 scope
- HMRC VAT API submission flow
- MTD for Income Tax support for sole trader/landlord mode
- payroll FPS/EPS workflow support
- Companies House filing package generation
- Corporation Tax XML submission integration

---

## 7. Product Principles

1. **Deterministic first**  
   Calculations, reconciliations, VAT logic, period summaries, and exports must be code-driven and repeatable.

2. **Evidence before judgement**  
   Every materially relevant output should be traceable back to bank data, invoice/receipt evidence, or explicit override.

3. **Config over prompt**  
   Tax treatment rules, counterparty profiles, categorisation logic, and override policies live in config files.

4. **Human review for uncertainty**  
   Mixed-use, partial exemption, entertainment, disallowed expenses, director loan edge cases, and missing evidence must be surfaced, not guessed.

5. **Local-first privacy model**  
   Runtime processing should work locally where possible. External APIs should be limited and explicit.

6. **Accountant-in-the-loop**  
   The product should reduce professional workload, not silently remove control.

---

## 8. High-Level Product Requirements

### 8.1 Core capabilities
- Financial data ingestion
- Document/evidence ingestion
- Evidence-to-transaction matching
- Categorisation and VAT treatment engine
- Reconciliation engine
- Tax obligation tracking
- Reporting/export engine
- Review queue and uncertainty management
- Knowledge base and rule retrieval
- CLI and optional lightweight web UI

### 8.2 System shape
The product should preserve a structured filesystem architecture because it is clean, inspectable, git-friendly, and easy to automate.

---

## 9. Proposed Filesystem Structure

```text
uk-accounting/
├─ 00-entity/
│  ├─ entity.yaml
│  ├─ counterparties.yaml
│  ├─ tax-profile.yaml
│
├─ 01-intake/
│  ├─ bank-statements/
│  │  ├─ revolut/
│  │  ├─ starling/
│  │  ├─ amex/
│  │  └─ csv-imports/
│  ├─ invoices-in/
│  ├─ invoices-out/
│  ├─ receipts/
│  ├─ payroll/
│  ├─ hmrc/
│  └─ correspondence/
│
├─ 02-normalized/
│  ├─ transactions/
│  ├─ documents/
│  ├─ extracted-fields/
│  └─ matches/
│
├─ 03-ledger/
│  ├─ transaction-register.yaml
│  ├─ invoice-register.yaml
│  ├─ vat-register.yaml
│  ├─ director-loan-account.yaml
│  ├─ dividend-register.yaml
│  ├─ fixed-assets.yaml
│  └─ journal-overrides.yaml
│
├─ 04-status/
│  ├─ reconciliation-status.yaml
│  ├─ filing-status.yaml
│  ├─ review-queue.yaml
│  ├─ deadlines.yaml
│  ├─ signals.jsonl
│  └─ sync-log.yaml
│
├─ 05-deliverables/
│  ├─ exports/
│  ├─ vat/
│  ├─ year-end/
│  ├─ payroll/
│  ├─ accountant-pack/
│  └─ financial-overview.md
│
├─ 06-knowledge-base/
│  ├─ atoms/
│  ├─ wiki/
│  ├─ hmrc-guidance/
│  └─ internal-rules/
│
├─ .planning/
│  ├─ tax-optimization-strategy.md
│  ├─ open-questions.md
│  └─ change-log.md
│
└─ cli/
   └─ uk_accounting
```

---

## 10. Functional Requirements

### 10.1 Entity setup
The system shall allow the user to define:
- company name, number, UTR
- VAT registration number and VAT scheme
- accounting reference date / year-end
- Corporation Tax period defaults
- bank accounts, cards, wallets
- payroll enabled/disabled
- director/shareholder identities
- accountant contact
- reporting basis and currency

### 10.2 Bank and transaction ingestion
The system shall:
- import CSVs from UK banks/cards
- optionally connect to Open Banking feeds later
- normalise transactions to a canonical schema
- deduplicate re-imports
- preserve raw source files and hashes
- support 2+ years of backfill

Canonical transaction fields:
- source account
- booking date
- value date
- amount
- currency
- counterparty
- reference
- imported raw description
- balance if available
- transaction id / import fingerprint

### 10.3 Document ingestion
The system shall ingest:
- PDF invoices
- photo receipts
- emailed invoices
- HMRC notices
- bank statements
- accountant emails

The system shall extract:
- supplier/customer
- invoice date
- tax point date where visible
- invoice number
- gross/net/VAT amounts
- VAT rate indication
- currency
- payment due date
- company number / VAT number if present

The system shall store:
- extracted fields
- OCR text where needed
- confidence
- source path
- checksum

### 10.4 Email ingestion
The system shall optionally connect to:
- Gmail / Outlook mailbox
- selected folders or labels only

The system shall:
- find invoices, receipts, statements, HMRC messages
- download attachments
- capture message metadata
- link correspondence to transactions or review cases

The system shall never silently ingest the full mailbox without scoped configuration.

### 10.5 Matching engine
The system shall match documents to transactions using:
- exact amount match
- date proximity windows
- supplier name similarity
- invoice/reference extraction
- payment method heuristics
- one-to-many / many-to-one support for batch settlements where appropriate

Match results must include:
- confidence score
- reason codes
- review flag
- manual override capability

### 10.6 Categorisation engine
The system shall classify transactions into UK bookkeeping/tax categories using:
1. deterministic vendor rules,
2. deterministic keyword rules,
3. optional LLM suggestion,
4. mandatory review thresholds for ambiguous categories.

Examples:
- software subscriptions
- travel
- accommodation
- professional fees
- bank charges
- training
- hardware
- capital asset purchase
- client entertainment
- staff entertainment
- home office / apportioned costs
- director loan movements
- payroll
- dividends
- tax payments

The engine must distinguish:
- book category
- tax treatment
- VAT treatment
- evidence completeness
- whether expense is potentially disallowable

### 10.7 VAT engine
The system shall:
- compute output VAT from issued invoices
- compute input VAT from purchases where recoverable
- support standard-rated, zero-rated, exempt, outside-scope, reverse-charge, and no-VAT cases
- support cash/accounting-basis setting by configuration where relevant
- generate period VAT summaries
- maintain digital record outputs suitable for MTD VAT workflows

VAT output examples:
- box-level summary
- transaction drilldown
- exception report
- missing VAT invoice report
- supplier VAT anomaly report

### 10.8 Corporation Tax readiness
The system shall prepare a year-end pack containing:
- profit and loss summary
- expense classification summary
- fixed asset additions
- director loan account activity
- dividend register
- tax-sensitive items flagged for accountant review
- supporting evidence index
- unresolved questions pack

The system shall not attempt autonomous CT600 filing in MVP.

### 10.9 Companies House accounts readiness
The system shall:
- track year-end deadline
- produce a management accounts pack
- export trial-balance-like summaries or mapped schedules for accountant consumption
- track whether accounts have been drafted, approved, and filed

### 10.10 PAYE / payroll support
If payroll is enabled, the system shall:
- track payroll evidence
- track pay runs
- record salaries, PAYE/NIC liabilities, pension, student loan deductions where applicable
- generate reminders for FPS/EPS activities
- flag missing submissions or missing payroll packs

### 10.11 Director loan and dividend support
The system shall:
- maintain a director loan ledger
- classify movements between company and director
- flag possible overdrawn loan risk
- maintain dividend declarations and payments register
- distinguish salary, reimbursement, loan, and dividend flows

### 10.12 Reconciliation engine
The system shall:
- reconcile bank balances to imported transaction totals
- detect missing months/statements
- detect unmatched transactions
- detect duplicate evidence
- detect invoices not paid
- detect payments without evidence
- detect VAT inconsistencies
- produce reconciliation status per period

### 10.13 Knowledge base
The system shall include a UK tax knowledge base containing:
- HMRC guidance extracts
- entity-specific policy/rule notes
- accountant answers to prior questions
- VAT treatment notes by supplier/counterparty
- director remuneration strategy notes
- deadlines and filing rules

### 10.14 Question and uncertainty pack
The system shall automatically generate:
- open questions for accountant
- anomaly report
- unresolved tax treatment cases
- missing evidence schedule
- draft email to accountant

### 10.15 Deliverables
The system shall generate:
- quarterly VAT pack
- monthly bookkeeping summary
- year-end accountant pack
- invoice register
- expense register
- evidence index
- review queue report
- financial overview markdown
- CSV exports

### 10.16 CLI
Initial CLI:

```bash
python -m uk_accounting sync transactions
python -m uk_accounting sync email
python -m uk_accounting sync documents

python -m uk_accounting query summary
python -m uk_accounting query vat --period 2026-Q2
python -m uk_accounting query balance
python -m uk_accounting query tasks
python -m uk_accounting query review-queue
python -m uk_accounting query director-loan

python -m uk_accounting export vat-pack --period 2026-Q2
python -m uk_accounting export accountant-pack --year 2025-2026
python -m uk_accounting export overview
python -m uk_accounting export csv --resource transactions

python -m uk_accounting hygiene
python -m uk_accounting hygiene --fix
```

---

## 11. Non-Functional Requirements

### 11.1 Security
- local encryption for sensitive files at rest
- mailbox tokens stored securely
- no external LLM calls by default at runtime
- explicit opt-in for any cloud AI usage
- full action audit log
- redaction-safe export mode

### 11.2 Reliability
- deterministic reruns produce same calculations from same inputs
- idempotent imports
- versioned config and rule sets
- backup/export support

### 11.3 Explainability
Every categorisation or calculation output must expose:
- source inputs
- rule used
- confidence
- override history
- unresolved dependencies

### 11.4 Performance
- 2 years of low-volume SMB data should process in minutes, not hours
- routine quarterly refresh should complete in under 5 minutes on a normal laptop target

### 11.5 Portability
- run on Windows first
- Docker-supported later
- filesystem-first, git-friendly design

---

## 12. AI Usage Policy

### 12.1 Allowed AI use
- code generation
- classifier suggestion
- document field extraction assistance
- draft summaries
- accountant question drafting
- knowledge base curation

### 12.2 Prohibited AI use
- final tax calculation without deterministic validation
- silent filing decisions
- changing rules between runs without config change
- overriding evidence gaps automatically

### 12.3 Safety controls
- lock categorisation rules in YAML
- require review for low-confidence suggestions
- keep full prompt/output logs where AI is used
- run validation scripts after AI-assisted changes

---

## 13. User Stories

### 13.1 Backfill
As a user, I want to import 24 months of CSVs and invoice PDFs so I can reconstruct prior periods without manual spreadsheet work.

### 13.2 VAT prep
As a user, I want a VAT period summary with box-level totals, exceptions, and supporting evidence so I can review or file with confidence.

### 13.3 Accountant handoff
As a user, I want a clean accountant pack with open questions so my accountant spends time on judgement, not document chasing.

### 13.4 Hygiene
As a user, I want the system to flag missing evidence, duplicates, and unmatched transactions so the books are kept tidy continuously.

### 13.5 Director oversight
As a director, I want the system to track dividends and loan account movements so I do not create year-end surprises.

---

## 14. Acceptance Criteria

### 14.1 MVP acceptance
MVP is successful if the user can:
1. define entity metadata,
2. import bank CSVs from at least 2 UK financial sources,
3. import invoices/receipts from folder and email,
4. auto-match at least 70% of straightforward transactions without manual intervention,
5. produce a quarterly VAT pack,
6. produce a year-end accountant pack,
7. generate an unresolved-questions list,
8. rerun the same period and get the same totals.

### 14.2 Quality gates
- no uncited calculation path
- every output row traceable to source evidence or rule
- every manual override logged
- no submission capability without explicit review confirmation

---

## 15. Suggested Technical Architecture

### 15.1 Stack
#### Core engine
- Python for ingestion, parsing, reconciliation, tax logic, CLI
- SQLite for local indexed state
- YAML/JSONL/Markdown for transparent config and outputs

#### Optional UI
- .NET 8 + Razor Pages front end
- lightweight local web app for review queue, dashboards, overrides
- Python engine invoked as background jobs or via API bridge

#### Document processing
- Python OCR/parsing pipeline
- PDF text extraction
- image preprocessing for receipts

#### Integrations
- Gmail / Microsoft Graph
- Open Banking later
- HMRC API adapters later

---

## 16. Data Model Summary

Core tables/entities:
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
- `filing_obligation`
- `review_case`
- `signal`
- `override_log`
- `export_run`

---

## 17. Reporting Outputs

### 17.1 VAT pack
- obligations/deadline
- sales VAT summary
- purchase VAT summary
- exception list
- invoice evidence index
- draft filing payload

### 17.2 Year-end pack
- P&L summary
- expense categories
- capital items
- loan account report
- dividend report
- unresolved issues
- evidence completeness report

### 17.3 Operational dashboard
- imported this month
- unmatched count
- missing evidence count
- next VAT deadline
- year-end countdown
- open accountant questions
- review queue by severity

---

## 18. Risks and Mitigations

### 18.1 Tax misclassification
**Risk:** wrong VAT or deductibility treatment  
**Mitigation:** rule-based core, confidence thresholds, review queue, accountant pack

### 18.2 Missing evidence
**Risk:** unsupported input VAT or weak audit trail  
**Mitigation:** evidence completeness checks and “cannot-finalise” rules

### 18.3 Regulatory drift
**Risk:** rules change over time  
**Mitigation:** versioned tax profiles, rule packs, knowledge base updates

### 18.4 Privacy
**Risk:** financial data leakage to third-party AI tools  
**Mitigation:** local-first runtime, optional offline/local model pathway, explicit cloud opt-in

### 18.5 Filing integration complexity
**Risk:** HMRC production approval and compliance overhead  
**Mitigation:** phase filing features after internal-prep MVP proves stable

---

## 19. Delivery Roadmap

### Phase 1 — Local prep engine
- entity config
- bank CSV import
- folder/email document ingest
- matching engine
- categorisation engine
- VAT summaries
- accountant pack
- CLI

### Phase 2 — Review UI
- Razor Pages dashboard
- overrides
- review queue
- open questions management
- export center

### Phase 3 — HMRC integration
- VAT obligations retrieval
- VAT submission flow
- filing state sync
- auth/token handling

### Phase 4 — Year-end extensions
- Corporation Tax mapping
- Companies House pack/export
- payroll support
- dividend/director remuneration workflows

### Phase 5 — Sole trader mode
- MTD for Income Tax mode
- quarterly updates
- annual update workflow

---

## 20. Open Decisions

1. Is the initial target strictly **UK limited company**, or should MVP also support sole trader mode?
2. Do you want **VAT-only first**, or full year-end readiness from day one?
3. Will runtime AI be:
   - disabled,
   - cloud model only,
   - local model only,
   - hybrid?
4. Should mailbox ingestion start with:
   - Outlook/Microsoft 365,
   - Gmail,
   - both?
5. Do you want the UI from the start, or CLI-first?

---

## 21. Recommended MVP

Recommended MVP:
- UK limited company only
- VAT registered
- no payroll in v1 unless essential
- imports from bank CSV + email + folder
- deterministic VAT pack
- accountant pack
- director loan and dividend tracking
- CLI-first, optional Razor review screen second

---

## 22. One-Line Product Summary

**A local-first UK accounting and tax automation system that ingests source evidence, reconciles transactions deterministically, applies configurable VAT/tax treatment, surfaces uncertainty, and produces accountant-ready outputs with a full audit trail.**
