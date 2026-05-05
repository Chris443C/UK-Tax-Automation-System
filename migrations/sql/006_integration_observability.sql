CREATE TABLE IF NOT EXISTS integration_run_event (
    run_event_id TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    operation TEXT NOT NULL,
    mode TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT NOT NULL,
    attempt_count INTEGER NOT NULL,
    max_attempts INTEGER NOT NULL,
    backoff_schedule_json TEXT NOT NULL,
    failure_classification TEXT,
    message TEXT,
    idempotency_key TEXT,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_integration_run_event_provider_status
    ON integration_run_event(provider, status);

CREATE INDEX IF NOT EXISTS idx_integration_run_event_finished_at
    ON integration_run_event(finished_at);

CREATE TABLE IF NOT EXISTS integration_idempotency (
    idempotency_key TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    operation TEXT NOT NULL,
    mode TEXT NOT NULL,
    status TEXT NOT NULL,
    result_json TEXT NOT NULL,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL
);
