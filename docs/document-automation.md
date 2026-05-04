# Document Automation

## Implemented Automation
- Invoice field extraction:
  - supplier
  - invoice number
  - invoice date
  - net/VAT/gross amounts
  - currency
- Receipt-specific parsing:
  - merchant/supplier
  - date
  - amount
- Confidence scoring:
  - per-field confidence map (`confidence_fields_json`)
  - aggregate confidence (`confidence_overall`)

## Processing Integration
- Extraction runs when text is available from PDF/OCR intake flow.
- Extracted values persist in `document_extraction`.
- Document class is updated based on extracted signal (e.g., receipt vs invoice).

## Review Utility
- Confidence output is designed for prioritizing manual review effort.
- Missing fields reduce confidence and remain transparent in stored metadata.
