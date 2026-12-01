-- A star schema beside the source tables. The declarations are the interface: do not change them.

CREATE TABLE dim_date (
    date_key INTEGER PRIMARY KEY,          -- 20260130 for 2026-01-30
    date     TEXT NOT NULL UNIQUE,
    year     INTEGER NOT NULL,
    quarter  INTEGER NOT NULL,
    month    INTEGER NOT NULL
);

CREATE TABLE dim_security (
    security_key INTEGER PRIMARY KEY,      -- 0 is the unknown member
    ticker       TEXT NOT NULL UNIQUE,
    name         TEXT NOT NULL,
    sector       TEXT NOT NULL,
    currency     TEXT NOT NULL
);

CREATE TABLE dim_client (
    client_key    INTEGER PRIMARY KEY,
    client_id     TEXT NOT NULL UNIQUE,
    name          TEXT NOT NULL,
    segment       TEXT NOT NULL,
    base_currency TEXT NOT NULL,
    risk_profile  TEXT NOT NULL,
    adviser       TEXT NOT NULL
);

CREATE TABLE dim_account (
    account_key  INTEGER PRIMARY KEY,
    account_id   TEXT NOT NULL UNIQUE,
    account_type TEXT NOT NULL,
    currency     TEXT NOT NULL,
    opened       TEXT NOT NULL
);

CREATE TABLE fact_transaction (
    transaction_id TEXT PRIMARY KEY,       -- kept on the fact: a degenerate dimension
    date_key       INTEGER NOT NULL REFERENCES dim_date (date_key),
    account_key    INTEGER NOT NULL REFERENCES dim_account (account_key),
    client_key     INTEGER NOT NULL REFERENCES dim_client (client_key),
    security_key   INTEGER NOT NULL REFERENCES dim_security (security_key),
    type           TEXT NOT NULL,
    quantity       INTEGER,                -- NULL for cash movements
    amount         REAL NOT NULL,          -- in the account's currency
    currency       TEXT NOT NULL,
    amount_usd     REAL NOT NULL
);

-- 1. Load the four dimensions.

-- 2. Load the fact.

-- 3. The partners' question: dividends and fees in US dollars by year and segment.
SELECT 'load the star first' AS todo;
