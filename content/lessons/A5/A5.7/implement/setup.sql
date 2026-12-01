-- The trade loader's working tables, as they stood after the close on Friday 30 October 2026.
-- Cash is the sum of every cash movement in `transactions`; positions are the holdings.

CREATE TABLE cash_balances (
    account_id TEXT PRIMARY KEY REFERENCES accounts (account_id),
    currency   TEXT NOT NULL,
    balance    REAL NOT NULL CHECK (balance >= 0)
);

CREATE TABLE positions (
    account_id TEXT NOT NULL REFERENCES accounts (account_id),
    ticker     TEXT NOT NULL REFERENCES securities (ticker),
    quantity   INTEGER NOT NULL CHECK (quantity >= 0),
    PRIMARY KEY (account_id, ticker)
);

CREATE TABLE trade_log (
    trade_id   TEXT PRIMARY KEY,
    account_id TEXT NOT NULL REFERENCES accounts (account_id),
    ticker     TEXT NOT NULL REFERENCES securities (ticker),
    side       TEXT NOT NULL CHECK (side IN ('BUY', 'SELL')),
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    price      REAL NOT NULL CHECK (price > 0),
    amount     REAL NOT NULL,
    trade_date TEXT NOT NULL
);

INSERT INTO cash_balances (account_id, currency, balance)
SELECT a.account_id, a.currency, ROUND(SUM(t.amount), 2)
FROM accounts AS a
JOIN transactions AS t ON t.account_id = a.account_id
GROUP BY a.account_id, a.currency;

INSERT INTO positions (account_id, ticker, quantity)
SELECT account_id, ticker, quantity FROM holdings;

-- Opened on Monday morning for the Nkosi Family Trust. Its cash row is created when the first
-- deposit settles, which has not happened yet.
INSERT INTO accounts (account_id, client_id, account_type, currency, opened)
VALUES ('ACC0073', 'C023', 'advisory', 'ZAR', '2026-11-02');
