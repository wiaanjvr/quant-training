-- The research database, as the ingestion pipeline builds it. Every statement can be run again safely.

-- ---------------------------------------------------------------- landing (part 1)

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

-- ---------------------------------------------------------------- publishing (part 2)

-- One row per version of a security. valid_from and valid_to are valid time: when the ticker, name
-- and currency were the security's own. valid_to is NULL for the current version. A version
-- applies from valid_from up to, but not including, valid_to.
CREATE TABLE IF NOT EXISTS security_master (
    security_id TEXT    NOT NULL,
    ticker      TEXT    NOT NULL,
    name        TEXT    NOT NULL,
    currency    TEXT    NOT NULL,
    valid_from  TEXT    NOT NULL,
    valid_to    TEXT,
    batch_id    TEXT    NOT NULL,  -- lineage: the batch, and the line of its securities.csv,
    source_line INTEGER NOT NULL,  -- that created this version
    PRIMARY KEY (security_id, valid_from)
) STRICT;

-- One row per version of a close. known_from and known_to are knowledge time: when the firm learned
-- this close, and when it learned a correction. A close for a past date is still true of that date;
-- what changes is what the firm believed about it. known_to is NULL for what it believes now.
CREATE TABLE IF NOT EXISTS prices (
    security_id TEXT    NOT NULL,
    price_date  TEXT    NOT NULL,
    close       REAL    NOT NULL,
    known_from  TEXT    NOT NULL,
    known_to    TEXT,
    batch_id    TEXT    NOT NULL,  -- lineage: prices.csv
    source_line INTEGER NOT NULL,
    PRIMARY KEY (security_id, price_date, known_from)
) STRICT;

-- The custodian's positions at the close of each business day.
CREATE TABLE IF NOT EXISTS positions (
    as_of       TEXT    NOT NULL,
    account_id  TEXT    NOT NULL,
    security_id TEXT    NOT NULL,
    quantity    INTEGER NOT NULL,
    batch_id    TEXT    NOT NULL,  -- lineage: positions.csv
    source_line INTEGER NOT NULL,
    PRIMARY KEY (as_of, account_id, security_id)
) STRICT;

-- One row per quality check for every batch that was checked.
CREATE TABLE IF NOT EXISTS quality_report (
    batch_id   TEXT    NOT NULL,
    check_name TEXT    NOT NULL,
    failures   INTEGER NOT NULL,
    status     TEXT    NOT NULL CHECK (status IN ('pass', 'fail')),
    PRIMARY KEY (batch_id, check_name)
) STRICT;

-- ---------------------------------------------------------------- reconciling (part 3)

-- One row per business date and measure: the custodian's control against the published tables.
CREATE TABLE IF NOT EXISTS reconciliation (
    business_date TEXT    NOT NULL,
    measure       TEXT    NOT NULL,  -- positions.rows, positions.quantity or market_value.<currency>
    control       REAL    NOT NULL,  -- the custodian's figure, from the published batch's manifest
    published     REAL    NOT NULL,  -- the same figure computed from the published tables
    difference    REAL    NOT NULL,  -- published - control
    agrees        INTEGER NOT NULL CHECK (agrees IN (0, 1)),
    PRIMARY KEY (business_date, measure)
) STRICT;
