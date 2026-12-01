-- A small dividend star whose security dimension keeps history: Lowther Offices (LWO) was classified
-- as Industrials until the end of 2024 and as Real Estate from 2025.
CREATE TABLE dim_security (
    security_key INTEGER PRIMARY KEY,
    ticker       TEXT NOT NULL,
    name         TEXT NOT NULL,
    sector       TEXT NOT NULL,
    valid_from   TEXT NOT NULL,
    valid_to     TEXT NOT NULL
);

INSERT INTO dim_security (ticker, name, sector, valid_from, valid_to)
SELECT ticker, name,
       CASE WHEN ticker = 'LWO' THEN 'Industrials' ELSE sector END,
       '2000-01-01',
       CASE WHEN ticker = 'LWO' THEN '2024-12-31' ELSE '9999-12-31' END
FROM securities
ORDER BY ticker;

INSERT INTO dim_security (ticker, name, sector, valid_from, valid_to)
VALUES ('LWO', 'Lowther Offices', 'Real Estate', '2025-01-01', '9999-12-31');

CREATE TABLE fact_dividend (
    transaction_id TEXT PRIMARY KEY,
    date           TEXT NOT NULL,
    account_id     TEXT NOT NULL,
    security_key   INTEGER NOT NULL REFERENCES dim_security (security_key),
    amount_usd     REAL NOT NULL
);

INSERT INTO fact_dividend (transaction_id, date, account_id, security_key, amount_usd)
SELECT t.transaction_id, t.date, t.account_id, d.security_key,
       t.amount * CASE WHEN t.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END
FROM transactions AS t
JOIN dim_security AS d ON d.ticker = t.ticker AND t.date BETWEEN d.valid_from AND d.valid_to
LEFT JOIN fx_rates AS fx ON fx.date = t.date AND fx.currency = t.currency
WHERE t.type = 'DIVIDEND';
