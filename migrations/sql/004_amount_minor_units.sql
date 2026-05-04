ALTER TABLE normalized_transaction
ADD COLUMN amount_minor INTEGER NOT NULL DEFAULT 0;

ALTER TABLE normalized_transaction
ADD COLUMN balance_after_minor INTEGER;

UPDATE normalized_transaction
SET amount_minor = CAST(ROUND(amount * 100, 0) AS INTEGER);

UPDATE normalized_transaction
SET balance_after_minor = CASE
    WHEN balance_after IS NULL THEN NULL
    ELSE CAST(ROUND(balance_after * 100, 0) AS INTEGER)
END;
