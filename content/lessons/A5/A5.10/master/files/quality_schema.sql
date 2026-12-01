-- The price feed's quality gate. Every statement can be run again safely.

-- Every line of the vendor's file, as it arrived, and where it came from.
CREATE TABLE IF NOT EXISTS feed_staging (
    batch_id    TEXT    NOT NULL,
    source_file TEXT    NOT NULL,  -- the file's name, without its folder
    source_line INTEGER NOT NULL,  -- the line's number in the file; the header is line 1
    date        TEXT,
    ticker      TEXT,
    close       REAL,              -- NULL where the file's close is empty
    volume      INTEGER,
    PRIMARY KEY (batch_id, source_line)
);

-- One row per failure: the line that failed, or for a missing row the date and ticker that should exist.
CREATE TABLE IF NOT EXISTS quality_failures (
    batch_id    TEXT    NOT NULL,
    check_name  TEXT    NOT NULL,
    date        TEXT    NOT NULL,
    ticker      TEXT    NOT NULL,
    source_line INTEGER            -- NULL for missing_row: there is no line
);

-- One row per check and batch.
CREATE TABLE IF NOT EXISTS quality_report (
    batch_id   TEXT    NOT NULL,
    check_name TEXT    NOT NULL,
    failures   INTEGER NOT NULL,
    status     TEXT    NOT NULL CHECK (status IN ('pass', 'fail')),
    PRIMARY KEY (batch_id, check_name)
);

-- What client statements read, each price with its lineage.
CREATE TABLE IF NOT EXISTS prices_clean (
    date        TEXT    NOT NULL,
    ticker      TEXT    NOT NULL,
    close       REAL    NOT NULL,
    volume      INTEGER NOT NULL,
    batch_id    TEXT    NOT NULL,
    source_file TEXT    NOT NULL,
    source_line INTEGER NOT NULL,
    PRIMARY KEY (date, ticker)
);
