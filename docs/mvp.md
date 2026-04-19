# UK Tax Automation System — MVP Definition

## 1. Objective

Deliver the smallest usable system that:
- ingests real financial data
- reconciles transactions deterministically
- produces a VAT-ready output
- produces an accountant-ready pack
- eliminates spreadsheet dependency

---

## 2. Scope

### Included
- UK limited company only
- VAT registered
- CSV bank import
- document ingestion (folder-based)
- basic email ingestion (optional)
- matching engine (rule-based)
- categorisation engine (rule-based)
- VAT calculation (standard cases)
- reconciliation checks
- review queue
- VAT pack export
- accountant pack export
- CLI interface

### Excluded
- HMRC API submission
- payroll
- corporation tax filing
- Companies House filing
- Open Banking
- advanced AI automation

---

## 3. Success Criteria

MVP is successful if:

- user can import 12–24 months of data
- ≥70% transactions auto-matched
- VAT pack generated without spreadsheets
- accountant pack usable without rework
- system produces identical outputs on rerun
- unresolved issues clearly surfaced

---

## 4. Key Outputs

- VAT summary (per period)
- VAT exception report
- transaction ledger
- matched/unmatched report
- accountant pack (Markdown + CSV)
- review queue

---

## 5. Constraints

- deterministic logic only
- no hidden automation
- all decisions traceable
- no silent overrides
