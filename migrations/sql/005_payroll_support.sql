CREATE TABLE IF NOT EXISTS payroll_entry (
    payroll_entry_id TEXT PRIMARY KEY,
    pay_period TEXT NOT NULL,
    pay_date TEXT NOT NULL,
    employee_name TEXT NOT NULL,
    gross_pay NUMERIC NOT NULL,
    paye_amount NUMERIC NOT NULL,
    nic_amount NUMERIC NOT NULL,
    net_pay NUMERIC NOT NULL,
    currency TEXT NOT NULL DEFAULT 'GBP',
    source_file TEXT NOT NULL,
    source_hash TEXT,
    imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    evidence_status TEXT NOT NULL DEFAULT 'sufficient' CHECK (evidence_status IN ('sufficient', 'partial', 'missing'))
);

CREATE INDEX IF NOT EXISTS idx_payroll_entry_pay_period
ON payroll_entry (pay_period);
