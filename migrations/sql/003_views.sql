DROP VIEW IF EXISTS vw_unmatched_transactions;
CREATE VIEW vw_unmatched_transactions AS
SELECT
    t.transaction_id,
    t.booking_date,
    t.amount,
    t.currency,
    t.counterparty_name,
    t.reference,
    t.description,
    t.period_key,
    t.status
FROM normalized_transaction t
LEFT JOIN match_result m
    ON m.transaction_id = t.transaction_id
   AND m.status = 'matched'
WHERE m.match_id IS NULL
  AND t.status = 'active';

DROP VIEW IF EXISTS vw_review_queue_open;
CREATE VIEW vw_review_queue_open AS
SELECT
    review_case_id,
    entity_type,
    entity_id,
    severity,
    issue_type,
    title,
    suggested_action,
    created_at,
    status,
    owner
FROM review_case
WHERE status IN ('open', 'in_progress');

DROP VIEW IF EXISTS vw_vat_period_summary;
CREATE VIEW vw_vat_period_summary AS
SELECT
    vat_period_key,
    COUNT(*) AS entry_count,
    ROUND(COALESCE(SUM(net_amount), 0), 2) AS total_net,
    ROUND(COALESCE(SUM(vat_amount), 0), 2) AS total_vat,
    ROUND(COALESCE(SUM(gross_amount), 0), 2) AS total_gross
FROM vat_entry
GROUP BY vat_period_key;

DROP VIEW IF EXISTS vw_missing_evidence;
CREATE VIEW vw_missing_evidence AS
SELECT
    l.ledger_entry_id,
    l.transaction_id,
    l.category,
    l.tax_treatment,
    l.evidence_status,
    t.booking_date,
    t.amount,
    t.counterparty_name
FROM ledger_entry l
JOIN normalized_transaction t
    ON t.transaction_id = l.transaction_id
WHERE l.evidence_status IN ('missing', 'partial');

DROP VIEW IF EXISTS vw_due_obligations;
CREATE VIEW vw_due_obligations AS
SELECT
    obligation_id,
    obligation_type,
    period_key,
    due_date,
    status,
    source,
    submitted_at,
    reference
FROM filing_obligation
WHERE status IN ('open', 'due_soon', 'overdue')
ORDER BY due_date ASC;
