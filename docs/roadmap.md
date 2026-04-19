# UK Tax Automation System — Roadmap

## 1. Roadmap Principles

The roadmap is built around four delivery rules:

1. **Ship useful slices early**
2. **Keep the core deterministic**
3. **Add automation only where review remains possible**
4. **Delay filing integrations until the internal prep workflow is stable**

The goal is to produce a usable bookkeeping and tax-prep engine quickly, then layer on UX and integrations.

---

## 2. Phase Summary

| Phase | Name | Primary Outcome |
|---|---|---|
| 1 | Core Engine MVP | Usable local bookkeeping and VAT prep system |
| 2 | Review UI | Faster daily use and manual review workflow |
| 3 | HMRC VAT Integration | End-to-end VAT obligation and submission support |
| 4 | Year-End Expansion | Strong accountant-ready year-end pack |
| 5 | Payroll Support | PAYE evidence and RTI workflow visibility |
| 6 | Sole Trader / MTD IT | Broader UK tax support beyond limited company mode |
| 7 | Advanced Automation | Higher automation and anomaly detection |

---

## 3. Phase 1 — Core Engine MVP

### Objective
Deliver a working local-first engine that can ingest data, reconcile it, classify it, and produce VAT and accountant-ready outputs.

### Features
- entity configuration
- tax-profile configuration
- bank CSV ingestion
- invoice and receipt ingestion
- folder-based document intake
- optional email attachment ingestion
- normalization pipeline
- document field extraction
- matching engine
- categorisation rules
- VAT logic
- review queue generation
- reconciliation checks
- VAT pack export
- accountant pack export
- CLI commands

### Deliverables
- working Python project
- SQLite local database
- YAML/JSONL filesystem structure
- CLI entrypoint
- first exports:
  - VAT pack
  - financial overview
  - accountant pack
  - CSV transaction export

### Success criteria
- can backfill at least 12–24 months of data
- can auto-match straightforward items at useful rates
- can produce a period VAT summary without spreadsheets
- can generate an unresolved-items list
- can rerun deterministically

### Risks
- extraction quality on poor invoices/receipts
- transaction CSV differences between banks
- VAT edge-case handling drifting too early into complexity

### Mitigation
- keep a constrained canonical schema
- review queue first, clever automation second
- hard-code a limited initial VAT treatment set

---

## 4. Phase 2 — Review UI

### Objective
Make the system easier to operate without depending on CLI-only workflows.

### Features
- dashboard
- review queue interface
- confidence filters
- unresolved issue screen
- override management
- filing/deadline dashboard
- export browser
- counterparty rules editor
- signals/task view

### Recommended stack
- .NET 8
- Razor Pages
- server-rendered UI
- local API/process bridge to Python engine

### Success criteria
- user can resolve edge cases through UI
- no need to edit YAML manually for normal operations
- exports and review cases are discoverable from dashboard

### Risks
- UI scope expanding too early
- logic duplication between UI and engine

### Mitigation
- keep UI thin
- keep Python as source of business logic truth

---

## 5. Phase 3 — HMRC VAT Integration

### Objective
Support digital VAT workflows beyond internal preparation.

### Features
- VAT obligations retrieval
- VAT period status sync
- authentication/token handling
- draft submission workflow
- submission confirmation capture
- liabilities/payments sync later if needed

### Deliverables
- HMRC VAT connector module
- credentials/config support
- submission-safe review flow
- audit trail around submission actions

### Success criteria
- user can see obligations in-app
- user can prepare a draft matching internal totals
- submission requires explicit review and confirmation
- submission state is logged

### Risks
- API auth friction
- environment approvals and production readiness
- mismatch between internal state and filing state

### Mitigation
- start read-only
- add submission only after internal numbers are stable
- maintain separate “draft” vs “submitted” states

---

## 6. Phase 4 — Year-End Expansion

### Objective
Turn the platform into a high-quality accountant handoff and year-end readiness system.

### Features
- Corporation Tax prep flags
- year-end reporting pack
- director loan account reporting
- dividend register reporting
- fixed asset schedule
- expense disallowable-item flagging
- mapped accountant export pack
- year-end checklist and open questions report

### Deliverables
- year-end pack templates
- director loan register outputs
- dividend register outputs
- fixed-asset schedule
- issue summary for accountant

### Success criteria
- accountant receives structured year-end evidence pack
- reduced need for ad hoc clarification emails
- director loan and dividend issues surfaced before year end

### Risks
- drifting into full statutory accounts production
- overconfidence in CT treatment rules

### Mitigation
- keep accountant review central
- treat this phase as readiness and structured handoff first

---

## 7. Phase 5 — Payroll Support

### Objective
Support small-company payroll evidence tracking and compliance visibility.

### Features
- payroll intake folder support
- payroll event records
- salary transaction tagging
- PAYE/NIC/pension evidence tracking
- FPS/EPS reminder logic
- payroll review cases

### Deliverables
- payroll register
- RTI reminder/report module
- payroll evidence completeness view

### Success criteria
- payroll documents can be linked to pay runs
- missing payroll evidence is visible
- recurring payroll obligations appear in task/deadline views

### Risks
- payroll rules become too broad too quickly
- pension edge cases increase complexity

### Mitigation
- keep payroll support lightweight initially
- focus on evidence and reminders before submission logic

---

## 8. Phase 6 — Sole Trader / MTD for Income Tax

### Objective
Expand the system to support non-limited-company users affected by MTD for Income Tax.

### Features
- sole trader profile mode
- property income support later if required
- quarterly update preparation
- annual update readiness workflow
- separate rule packs for non-company treatment

### Deliverables
- alternate entity profile
- income-tax mode rules
- quarterly summary exports
- annual adjustment/review workflow

### Success criteria
- system supports entity-mode switching cleanly
- tax logic remains isolated by mode
- reporting outputs adapt correctly by entity type

### Risks
- mixing limited company and sole trader concepts in one ruleset
- over-expanding before limited company mode is mature

### Mitigation
- isolate rules by profile type
- only begin after limited company workflow is stable

---

## 9. Phase 7 — Advanced Automation

### Objective
Improve efficiency and operational intelligence without reducing reviewability.

### Features
- Open Banking import connectors
- anomaly detection
- smart counterparty enrichment
- better invoice/reference resolution
- automated accountant question packs
- trend analysis and spend intelligence
- filing readiness scoring

### Deliverables
- smarter ingestion
- anomaly reports
- adaptive suggestions
- richer dashboard analytics

### Success criteria
- reduced manual review time
- higher automatic match rates
- better surfacing of unusual items

### Risks
- false confidence from automation
- AI-driven suggestions being mistaken for facts

### Mitigation
- preserve confidence labels
- keep all advanced automation reviewable and reversible

---

## 10. Suggested Milestones

## Milestone 1 — Foundations
- repository structure created
- config schemas defined
- sample data loaded
- SQLite initialized

## Milestone 2 — Ingestion Working
- bank CSV import works
- document intake works
- normalized records visible

## Milestone 3 — Matching + Categorisation
- first pass match engine works
- category rules work
- review queue starts filling correctly

## Milestone 4 — VAT Pack Generation
- VAT outputs are generated for a test quarter
- exceptions are visible
- evidence linkage is intact

## Milestone 5 — Accountant Pack
- year-end style export works
- unresolved questions pack works
- key summaries export reliably

## Milestone 6 — Review UI
- unresolved items manageable from UI
- overrides persist correctly
- dashboard becomes day-to-day control surface

## Milestone 7 — HMRC VAT Read-Only
- obligations visible
- filing states visible
- no submission yet

## Milestone 8 — HMRC VAT Submission
- reviewed draft submission flow works
- audit trail completes end-to-end

---

## 11. MVP Recommendation

Recommended MVP boundary:

### Include
- UK limited company only
- VAT-focused workflows
- document + transaction ingestion
- deterministic matching/categorisation
- accountant pack
- director loan and dividend visibility
- CLI-first execution

### Exclude initially
- payroll filing
- Corporation Tax submission
- Companies House filing
- Open Banking live feeds
- sole trader mode
- extensive AI automation

This MVP is the smallest useful version that can save real time without introducing filing risk.

---

## 12. Team / Workstream Split

If building in parallel, split work as:

### Workstream A — Core engine
- schemas
- normalization
- VAT logic
- exports

### Workstream B — Intake and extraction
- CSV parsers
- document ingestion
- extraction pipeline
- email integration

### Workstream C — Review and UI
- dashboard
- review queue
- overrides
- export browser

### Workstream D — Compliance integrations
- HMRC connectors
- auth
- filing state sync

---

## 13. Exit Criteria by Phase

### Phase 1 exit
- user can import, classify, reconcile, and export without spreadsheets

### Phase 2 exit
- user can manage reviews and overrides without file editing

### Phase 3 exit
- user can review VAT obligations and optionally submit through a controlled workflow

### Phase 4 exit
- accountant can receive a high-quality year-end pack with reduced clarification effort

### Phase 5 exit
- payroll evidence and tasking are visible and actionable

### Phase 6 exit
- alternate UK entity mode works without contaminating limited company logic

### Phase 7 exit
- automation reduces manual effort without reducing trust

---

## 14. Final Delivery Principle

Build this as a **deterministic accounting operations platform first**.

Do not let it become:
- a vague AI finance assistant
- a black-box tax calculator
- an overengineered ERP clone

The best path is:
1. ingest cleanly
2. reconcile deterministically
3. classify transparently
4. export useful packs
5. add filing integrations later
