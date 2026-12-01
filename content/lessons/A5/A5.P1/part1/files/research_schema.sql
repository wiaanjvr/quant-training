-- The research database, as the ingestion pipeline builds it. Every statement can be run again safely.

-- One row per batch: one delivery of one business day.
CREATE TABLE IF NOT EXISTS load_log (
    batch_id      TEXT    NOT NULL PRIMARY KEY,  -- business date and delivery, for example '2026-10-29/2'
    business_date TEXT    NOT NULL,              -- YYYY-MM-DD, the name of the day's folder
    delivery      INTEGER NOT NULL,              -- from the manifest: 1, then 2 for a resend, and so on
    status        TEXT    NOT NULL CHECK (status IN ('failed', 'staged', 'blocked', 'published')),
    rows_staged   INTEGER NOT NULL,              -- rows staged from the three files; 0 when it failed
    manifest      TEXT,                          -- the manifest's text exactly as delivered, if it was read
    message       TEXT                           -- why the batch failed or was blocked; NULL otherwise
) STRICT;

-- Each line of the three files, tidied and typed but not yet judged.
-- source_line is the line's number in its file; the header is line 1.
CREATE TABLE IF NOT EXISTS stg_securities (
    batch_id    TEXT    NOT NULL,
    source_line INTEGER NOT NULL,
    security_id TEXT    NOT NULL,
    ticker      TEXT    NOT NULL,
    name        TEXT    NOT NULL,
    currency    TEXT    NOT NULL,
    PRIMARY KEY (batch_id, source_line)
) STRICT;

CREATE TABLE IF NOT EXISTS stg_prices (
    batch_id    TEXT    NOT NULL,
    source_line INTEGER NOT NULL,
    price_date  TEXT    NOT NULL,
    ticker      TEXT    NOT NULL,
    close       REAL    NOT NULL,
    PRIMARY KEY (batch_id, source_line)
) STRICT;

CREATE TABLE IF NOT EXISTS stg_positions (
    batch_id    TEXT    NOT NULL,
    source_line INTEGER NOT NULL,
    account_id  TEXT    NOT NULL,
    ticker      TEXT    NOT NULL,
    quantity    INTEGER NOT NULL,
    PRIMARY KEY (batch_id, source_line)
) STRICT;
