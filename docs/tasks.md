# UK Tax Automation System — Task Breakdown

## 1. Phase 1 — Foundations

### Repo Setup
- [ ] Initialize repo structure
- [ ] Add docs (PRD, architecture, roadmap, schemas)
- [ ] Configure Python project (pyproject.toml)
- [ ] Setup virtual environment

### Core Models
- [ ] Define entity schema
- [ ] Define transaction schema
- [ ] Define document schema
- [ ] Define ledger schema

---

## 2. Phase 2 — Ingestion

### CSV Import
- [ ] Build CSV parser
- [ ] Normalize fields
- [ ] Handle multiple bank formats
- [ ] Deduplicate imports

### File Intake
- [ ] Scan intake folders
- [ ] Register documents
- [ ] Generate file hashes

---

## 3. Phase 3 — Extraction

- [ ] PDF text extraction
- [ ] Receipt OCR (basic)
- [ ] Invoice field parser
- [ ] Confidence scoring

---

## 4. Phase 4 — Matching

- [ ] Implement amount matching
- [ ] Implement date window logic
- [ ] Implement supplier matching
- [ ] Add confidence scoring
- [ ] Generate match results

---

## 5. Phase 5 — Categorisation

- [ ] Implement counterparty rules
- [ ] Implement keyword rules
- [ ] Add fallback category logic
- [ ] Add manual override capability

---

## 6. Phase 6 — VAT Engine

- [ ] Define VAT treatments
- [ ] Map transactions to VAT rules
- [ ] Calculate VAT amounts
- [ ] Generate VAT summary

---

## 7. Phase 7 — Reconciliation

- [ ] Detect unmatched transactions
- [ ] Detect duplicates
- [ ] Validate totals
- [ ] Generate reconciliation report

---

## 8. Phase 8 — Exports

- [ ] VAT pack generator
- [ ] Accountant pack generator
- [ ] CSV export
- [ ] Markdown reports

---

## 9. Phase 9 — CLI

- [ ] sync command
- [ ] query command
- [ ] export command
- [ ] hygiene command

---

## 10. Phase 10 — Review Layer

- [ ] Review queue generation
- [ ] Issue classification
- [ ] Status tracking

---

## 11. Definition of Done

- [ ] End-to-end flow works on real data
- [ ] VAT output validated manually
- [ ] Accountant pack reviewed and accepted
- [ ] No spreadsheet required
- [ ] Rerun produces identical results
