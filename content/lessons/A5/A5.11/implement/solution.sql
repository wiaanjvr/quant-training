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

-- 1. The dimensions. Leaving the key out of the column list lets INTEGER PRIMARY KEY number the rows.
INSERT INTO dim_date (date_key, date, year, quarter, month)
SELECT DISTINCT
    CAST(strftime('%Y%m%d', date) AS INTEGER),
    date,
    CAST(strftime('%Y', date) AS INTEGER),
    (CAST(strftime('%m', date) AS INTEGER) + 2) / 3,      -- integer division: months 1-3 give 1
    CAST(strftime('%m', date) AS INTEGER)
FROM prices;

INSERT INTO dim_security (security_key, ticker, name, sector, currency)
VALUES (0, 'n/a', 'Not applicable', 'Not applicable', 'n/a');

INSERT INTO dim_security (ticker, name, sector, currency)
SELECT ticker, name, sector, currency FROM securities ORDER BY ticker;

INSERT INTO dim_client (client_id, name, segment, base_currency, risk_profile, adviser)
SELECT client_id, name, segment, base_currency, risk_profile, adviser FROM clients ORDER BY client_id;

INSERT INTO dim_account (account_id, account_type, currency, opened)
SELECT account_id, account_type, currency, opened FROM accounts ORDER BY account_id;

-- 2. The fact: one row per transaction, every natural key swapped for a surrogate key.
INSERT INTO fact_transaction
    (transaction_id, date_key, account_key, client_key, security_key,
     type, quantity, amount, currency, amount_usd)
SELECT
    t.transaction_id,
    d.date_key,
    da.account_key,
    dc.client_key,
    COALESCE(ds.security_key, 0),                          -- cash movements: the unknown member
    t.type,
    t.quantity,
    t.amount,
    t.currency,
    -- A missing rate for a non-dollar currency stays NULL, and NOT NULL refuses it.
    t.amount * CASE WHEN t.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END
FROM transactions AS t
JOIN dim_date AS d ON d.date = t.date
JOIN dim_account AS da ON da.account_id = t.account_id
JOIN accounts AS a ON a.account_id = t.account_id
JOIN dim_client AS dc ON dc.client_id = a.client_id
LEFT JOIN dim_security AS ds ON ds.ticker = t.ticker
LEFT JOIN fx_rates AS fx ON fx.date = t.date AND fx.currency = t.currency;

-- 3. The partners' question, answered from the star.
SELECT
    d.year,
    c.segment,
    SUM(CASE WHEN f.type = 'DIVIDEND' THEN f.amount_usd ELSE 0 END) AS dividends_usd,
    -SUM(CASE WHEN f.type = 'FEE' THEN f.amount_usd ELSE 0 END) AS fees_usd
FROM fact_transaction AS f
JOIN dim_date AS d ON d.date_key = f.date_key
JOIN dim_client AS c ON c.client_key = f.client_key
GROUP BY d.year, c.segment
ORDER BY d.year, c.segment;
