CREATE INDEX IF NOT EXISTS idx_normalized_transaction_booking_date
ON normalized_transaction (booking_date);

CREATE INDEX IF NOT EXISTS idx_normalized_transaction_period_key
ON normalized_transaction (period_key);

CREATE INDEX IF NOT EXISTS idx_normalized_transaction_counterparty_name
ON normalized_transaction (counterparty_name);

CREATE INDEX IF NOT EXISTS idx_document_document_class
ON document (document_class);

CREATE INDEX IF NOT EXISTS idx_document_source_hash
ON document (source_hash);

CREATE INDEX IF NOT EXISTS idx_document_extraction_document_id
ON document_extraction (document_id);

CREATE INDEX IF NOT EXISTS idx_document_extraction_invoice_number
ON document_extraction (invoice_number);

CREATE INDEX IF NOT EXISTS idx_document_extraction_invoice_date
ON document_extraction (invoice_date);

CREATE INDEX IF NOT EXISTS idx_match_result_transaction_id
ON match_result (transaction_id);

CREATE INDEX IF NOT EXISTS idx_match_result_document_id
ON match_result (document_id);

CREATE INDEX IF NOT EXISTS idx_match_result_status
ON match_result (status);

CREATE INDEX IF NOT EXISTS idx_ledger_entry_transaction_id
ON ledger_entry (transaction_id);

CREATE INDEX IF NOT EXISTS idx_ledger_entry_category
ON ledger_entry (category);

CREATE INDEX IF NOT EXISTS idx_ledger_entry_tax_treatment
ON ledger_entry (tax_treatment);

CREATE INDEX IF NOT EXISTS idx_vat_entry_period_key
ON vat_entry (vat_period_key);

CREATE INDEX IF NOT EXISTS idx_vat_entry_ledger_entry_id
ON vat_entry (ledger_entry_id);

CREATE INDEX IF NOT EXISTS idx_review_case_status
ON review_case (status);

CREATE INDEX IF NOT EXISTS idx_review_case_severity
ON review_case (severity);

CREATE INDEX IF NOT EXISTS idx_review_case_entity
ON review_case (entity_type, entity_id);

CREATE INDEX IF NOT EXISTS idx_filing_obligation_due_date
ON filing_obligation (due_date);

CREATE INDEX IF NOT EXISTS idx_filing_obligation_status
ON filing_obligation (status);

CREATE INDEX IF NOT EXISTS idx_signal_created_at
ON signal (created_at);

CREATE INDEX IF NOT EXISTS idx_override_log_entity
ON override_log (entity_type, entity_id);

CREATE INDEX IF NOT EXISTS idx_export_run_export_type
ON export_run (export_type);
