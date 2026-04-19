PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS entity_profile (
    id INTEGER PRIMARY KEY,
    legal_name TEXT NOT NULL,
    trading_name TEXT,
    company_number TEXT,
    utr TEXT,
    vat_number TEXT,
    country TEXT DEFAULT 'UK',
    base_currency TEXT NOT NULL DEFAULT 'GBP',
    incorporation_date TEXT,
    accounting_reference_date TEXT,
    entity_type TEXT NOT NULL DEFAULT 'private_limited_company',
    vat_registered INTEGER NOT NULL DEFAULT 0 CHECK (vat_registered IN (0, 1)),
    payroll_enabled INTEGER NOT NULL DEFAULT 0 CHECK (payroll_enabled IN (0, 1)),
    companies_house_filing_required INTEGER NOT NULL DEFAULT 1 CHECK (companies_house_filing_required IN (0, 1)),
    corporation_tax_required INTEGER NOT NULL DEFAULT 1 CHECK (corporation_tax_required IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS counterparty (
    counterparty_id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    type TEXT NOT NULL,
    aliases_json TEXT,
    default_category TEXT,
    default_vat_treatment TEXT,
    evidence_required TEXT,
    auto_match_enabled INTEGER NOT NULL DEFAULT 1 CHECK (auto_match_enabled IN (0, 1)),
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS raw_transaction (
    raw_transaction_id TEXT PRIMARY KEY,
    source_system TEXT NOT NULL,
    source_file TEXT NOT NULL,
    source_hash TEXT,
    imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    record_index INTEGER,
    raw_payload_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS normalized_transaction (
    transaction_id TEXT PRIMARY KEY,
    raw_transaction_id TEXT,
    source_account_id TEXT NOT NULL,
    source_account_type TEXT,
    booking_date TEXT NOT NULL,
    value_date TEXT,
    amount NUMERIC NOT NULL,
    currency TEXT NOT NULL,
    direction TEXT NOT NULL CHECK (direction IN ('inflow', 'outflow', 'neutral')),
    counterparty_name TEXT,
    reference TEXT,
    description TEXT,
    balance_after NUMERIC,
    import_fingerprint TEXT,
    period_key TEXT,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'reversed', 'duplicate', 'ignored')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (raw_transaction_id) REFERENCES raw_transaction(raw_transaction_id)
);

CREATE TABLE IF NOT EXISTS document (
    document_id TEXT PRIMARY KEY,
    source_path TEXT NOT NULL,
    source_hash TEXT,
    source_type TEXT NOT NULL CHECK (source_type IN ('file_import', 'email_attachment', 'manual_upload', 'api_sync')),
    original_filename TEXT,
    media_type TEXT,
    imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    document_class TEXT NOT NULL DEFAULT 'unknown' CHECK (
        document_class IN (
            'purchase_invoice', 'sales_invoice', 'receipt', 'statement',
            'hmrc_notice', 'payroll_record', 'correspondence', 'unknown'
        )
    ),
    language TEXT,
    page_count INTEGER,
    ocr_required INTEGER NOT NULL DEFAULT 0 CHECK (ocr_required IN (0, 1)),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'archived', 'ignored')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS document_extraction (
    extraction_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    extractor_version TEXT,
    extracted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    supplier_name TEXT,
    customer_name TEXT,
    invoice_number TEXT,
    invoice_date TEXT,
    tax_point_date TEXT,
    due_date TEXT,
    net_amount NUMERIC,
    vat_amount NUMERIC,
    gross_amount NUMERIC,
    currency TEXT,
    vat_number TEXT,
    vat_rate_detected NUMERIC,
    confidence_overall NUMERIC,
    confidence_fields_json TEXT,
    extracted_text_path TEXT,
    review_required INTEGER NOT NULL DEFAULT 0 CHECK (review_required IN (0, 1)),
    FOREIGN KEY (document_id) REFERENCES document(document_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS match_result (
    match_id TEXT PRIMARY KEY,
    transaction_id TEXT NOT NULL,
    document_id TEXT NOT NULL,
    match_type TEXT NOT NULL CHECK (match_type IN ('one_to_one', 'one_to_many', 'many_to_one', 'suggested_only')),
    confidence NUMERIC NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('matched', 'suggested', 'rejected', 'unresolved')),
    reason_codes_json TEXT,
    matched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    review_required INTEGER NOT NULL DEFAULT 0 CHECK (review_required IN (0, 1)),
    manual_override INTEGER NOT NULL DEFAULT 0 CHECK (manual_override IN (0, 1)),
    FOREIGN KEY (transaction_id) REFERENCES normalized_transaction(transaction_id) ON DELETE CASCADE,
    FOREIGN KEY (document_id) REFERENCES document(document_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS ledger_entry (
    ledger_entry_id TEXT PRIMARY KEY,
    transaction_id TEXT NOT NULL,
    document_id TEXT,
    category TEXT NOT NULL,
    category_source TEXT NOT NULL CHECK (
        category_source IN ('override', 'counterparty_rule', 'keyword_rule', 'heuristic', 'ai_suggestion', 'manual_review')
    ),
    tax_treatment TEXT NOT NULL CHECK (
        tax_treatment IN (
            'allowable_business_expense', 'disallowable', 'capital', 'sales_income',
            'director_loan', 'dividend', 'payroll', 'tax_payment', 'unknown'
        )
    ),
    vat_treatment TEXT,
    evidence_status TEXT NOT NULL CHECK (evidence_status IN ('sufficient', 'partial', 'missing', 'not_required')),
    review_status TEXT NOT NULL CHECK (review_status IN ('not_required', 'required', 'completed')),
    disallowable_flag INTEGER NOT NULL DEFAULT 0 CHECK (disallowable_flag IN (0, 1)),
    capital_asset_flag INTEGER NOT NULL DEFAULT 0 CHECK (capital_asset_flag IN (0, 1)),
    payroll_flag INTEGER NOT NULL DEFAULT 0 CHECK (payroll_flag IN (0, 1)),
    director_loan_flag INTEGER NOT NULL DEFAULT 0 CHECK (director_loan_flag IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (transaction_id) REFERENCES normalized_transaction(transaction_id) ON DELETE CASCADE,
    FOREIGN KEY (document_id) REFERENCES document(document_id)
);

CREATE TABLE IF NOT EXISTS vat_entry (
    vat_entry_id TEXT PRIMARY KEY,
    ledger_entry_id TEXT NOT NULL,
    vat_period_key TEXT NOT NULL,
    vat_treatment TEXT NOT NULL CHECK (
        vat_treatment IN (
            'standard_input', 'standard_output', 'zero_rated', 'exempt',
            'outside_scope', 'reverse_charge_services', 'reverse_charge_goods',
            'no_vat_evidence', 'mixed_review'
        )
    ),
    vat_code TEXT,
    net_amount NUMERIC,
    vat_amount NUMERIC,
    gross_amount NUMERIC,
    recoverable_flag INTEGER NOT NULL DEFAULT 0 CHECK (recoverable_flag IN (0, 1)),
    reverse_charge_flag INTEGER NOT NULL DEFAULT 0 CHECK (reverse_charge_flag IN (0, 1)),
    box_mapping_json TEXT,
    review_required INTEGER NOT NULL DEFAULT 0 CHECK (review_required IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ledger_entry_id) REFERENCES ledger_entry(ledger_entry_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS director_loan_entry (
    director_loan_entry_id TEXT PRIMARY KEY,
    transaction_id TEXT NOT NULL,
    director_name TEXT NOT NULL,
    movement_type TEXT NOT NULL CHECK (
        movement_type IN (
            'director_paid_company_expense', 'company_paid_director_personal',
            'loan_to_director', 'loan_from_director', 'repayment_to_director',
            'repayment_from_director', 'unclear'
        )
    ),
    amount NUMERIC NOT NULL,
    currency TEXT NOT NULL DEFAULT 'GBP',
    effective_date TEXT NOT NULL,
    notes TEXT,
    review_required INTEGER NOT NULL DEFAULT 0 CHECK (review_required IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (transaction_id) REFERENCES normalized_transaction(transaction_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS dividend_entry (
    dividend_entry_id TEXT PRIMARY KEY,
    declaration_date TEXT NOT NULL,
    payment_date TEXT,
    shareholder_name TEXT NOT NULL,
    amount NUMERIC NOT NULL,
    currency TEXT NOT NULL DEFAULT 'GBP',
    supporting_document_id TEXT,
    status TEXT NOT NULL CHECK (status IN ('draft', 'recorded', 'paid', 'cancelled')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (supporting_document_id) REFERENCES document(document_id)
);

CREATE TABLE IF NOT EXISTS review_case (
    review_case_id TEXT PRIMARY KEY,
    entity_type TEXT NOT NULL CHECK (entity_type IN ('transaction', 'document', 'match', 'vat_entry', 'director_loan', 'filing', 'system')),
    entity_id TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    issue_type TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    suggested_action TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL CHECK (status IN ('open', 'in_progress', 'resolved', 'dismissed')),
    owner TEXT,
    resolution_notes TEXT,
    resolved_at TEXT
);

CREATE TABLE IF NOT EXISTS filing_obligation (
    obligation_id TEXT PRIMARY KEY,
    obligation_type TEXT NOT NULL CHECK (
        obligation_type IN (
            'vat_return', 'corporation_tax_payment', 'corporation_tax_return',
            'companies_house_accounts', 'fps', 'eps', 'confirmation_statement'
        )
    ),
    period_key TEXT,
    due_date TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('open', 'due_soon', 'submitted', 'paid', 'overdue', 'cancelled')),
    source TEXT,
    submitted_at TEXT,
    reference TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS signal (
    signal_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    severity TEXT NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    signal_type TEXT NOT NULL,
    entity_type TEXT,
    entity_id TEXT,
    message TEXT NOT NULL,
    run_id TEXT
);

CREATE TABLE IF NOT EXISTS override_log (
    override_id TEXT PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    field_name TEXT NOT NULL,
    old_value TEXT,
    new_value TEXT,
    changed_by TEXT NOT NULL,
    reason TEXT,
    changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS export_run (
    export_run_id TEXT PRIMARY KEY,
    export_type TEXT NOT NULL,
    period_key TEXT,
    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TEXT,
    status TEXT NOT NULL CHECK (status IN ('started', 'completed', 'failed')),
    output_paths_json TEXT,
    warnings_count INTEGER NOT NULL DEFAULT 0
);
