-- The custodian's statement of positions at the close of 30 October 2026, loaded exactly as delivered.
-- The custodian reports settled positions; one line per position, plus one cash line per account with no
-- ticker and the cash balance in `quantity`. The file has no key: nothing stopped a line being repeated.
CREATE TABLE custodian_positions (
    account_id TEXT NOT NULL,
    ticker     TEXT,
    quantity   NUMERIC NOT NULL
);

-- Every position in the book, except those the custodian reports differently (below).
INSERT INTO custodian_positions (account_id, ticker, quantity)
SELECT account_id, ticker, quantity
FROM holdings
WHERE NOT (account_id = 'ACC0034' AND ticker IN ('BSA', 'FEL', 'LDR', 'NGB', 'TMH'))
  AND NOT (account_id = 'ACC0041' AND ticker = 'OKG')
  AND NOT (account_id = 'ACC0060' AND ticker = 'PNF');

INSERT INTO custodian_positions (account_id, ticker, quantity) VALUES
    -- ACC0034 traded on 30 October; those trades settle on 3 November, so the custodian still shows the
    -- positions as they were before them.
    ('ACC0034', 'BSA', 6480),
    ('ACC0034', 'FEL', 4070),
    ('ACC0034', 'LDR', 2630),
    ('ACC0034', 'NGB', 474),
    ('ACC0034', 'EMW', 3980),
    ('ACC0034', 'EMW', 3980),
    -- Not explained by any trade.
    ('ACC0041', 'OKG', 30300),
    ('ACC0012', 'HXR', 1500),
    -- A repeated line for a position that agrees.
    ('ACC0010', 'GRB', 74500);

-- Cash lines: no ticker, the cash balance in the account's currency in `quantity`.
INSERT INTO custodian_positions (account_id, ticker, quantity)
SELECT account_id, NULL, ROUND(SUM(amount), 2)
FROM transactions
GROUP BY account_id;
