-- The morning position pipeline. Every statement can be run again safely.

-- Stage 1, land: every line of every file, as text, exactly as it arrived.
CREATE TABLE IF NOT EXISTS raw_positions (
    batch_id     TEXT    NOT NULL,  -- the date in the file's name, YYYY-MM-DD
    line_no      INTEGER NOT NULL,  -- the line's number in the file; the header is line 1
    account_id   TEXT,
    ticker       TEXT,
    quantity     TEXT,
    market_value TEXT,
    currency     TEXT,
    PRIMARY KEY (batch_id, line_no)
);

-- Stage 2, validate: the lines refused, and why.
CREATE TABLE IF NOT EXISTS rejects (
    batch_id TEXT    NOT NULL,
    line_no  INTEGER NOT NULL,
    reason   TEXT    NOT NULL,      -- 'unknown account' or 'unknown ticker'
    PRIMARY KEY (batch_id, line_no)
);

-- Stage 3, publish: what the reports read.
CREATE TABLE IF NOT EXISTS positions (
    as_of        TEXT    NOT NULL,
    account_id   TEXT    NOT NULL,
    ticker       TEXT    NOT NULL,
    quantity     INTEGER NOT NULL,
    market_value REAL    NOT NULL,
    currency     TEXT    NOT NULL,
    PRIMARY KEY (as_of, account_id, ticker)
);

-- One row per batch: how far it got.
CREATE TABLE IF NOT EXISTS load_log (
    batch_id       TEXT PRIMARY KEY,
    source_file    TEXT NOT NULL,
    status         TEXT NOT NULL CHECK (status IN ('landed', 'published', 'failed')),
    rows_landed    INTEGER,
    rows_published INTEGER,
    rows_rejected  INTEGER,
    message        TEXT,
    updated_at     TEXT NOT NULL
);
