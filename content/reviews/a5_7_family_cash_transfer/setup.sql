-- Client cash, as it stood after the close on Friday 30 October 2026, and the log of internal transfers.
CREATE TABLE cash_balances (
    account_id TEXT PRIMARY KEY REFERENCES accounts (account_id),
    currency   TEXT NOT NULL,
    balance    REAL NOT NULL CHECK (balance >= 0)
);

INSERT INTO cash_balances (account_id, currency, balance)
SELECT a.account_id, a.currency, ROUND(SUM(t.amount), 2)
FROM accounts AS a
JOIN transactions AS t ON t.account_id = a.account_id
GROUP BY a.account_id, a.currency;

CREATE TABLE cash_transfers (
    transfer_id   TEXT PRIMARY KEY,
    from_account  TEXT NOT NULL REFERENCES accounts (account_id),
    to_account    TEXT NOT NULL REFERENCES accounts (account_id),
    amount        REAL NOT NULL CHECK (amount > 0),
    transfer_date TEXT NOT NULL,
    CHECK (from_account <> to_account)
);
