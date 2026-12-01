-- The advisers' book of positions, as the 07:00 load left it on Monday 2 November 2026.
CREATE TABLE positions (
    account_id TEXT NOT NULL REFERENCES accounts (account_id),
    ticker     TEXT NOT NULL REFERENCES securities (ticker),
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    restricted INTEGER NOT NULL DEFAULT 0 CHECK (restricted IN (0, 1)),
    updated_at TEXT NOT NULL,
    PRIMARY KEY (account_id, ticker)
);

INSERT INTO positions (account_id, ticker, quantity, updated_at)
SELECT account_id, ticker, quantity, '2026-11-02 07:00' FROM holdings;

-- Ingrid Solberg's restrictions: shares pledged as collateral or held under a lock-up. The custodian
-- knows nothing about them; only compliance sets them.
UPDATE positions SET restricted = 1
WHERE (account_id, ticker) IN (
    VALUES ('ACC0021', 'AVP'), ('ACC0006', 'WRW'), ('ACC0057', 'AMM'), ('ACC0048', 'CDG'), ('ACC0053', 'ELB')
);

-- The custodian's corrected file, received at 10:40 and staged exactly as it arrived.
CREATE TABLE custodian_snapshot (
    account_id TEXT NOT NULL,
    ticker     TEXT NOT NULL,
    quantity   INTEGER NOT NULL
);

INSERT INTO custodian_snapshot (account_id, ticker, quantity) VALUES
    ('ACC0006', 'AMM', 83000),
    ('ACC0006', 'DNP', 64000),
    ('ACC0006', 'HVU', 28100),
    ('ACC0006', 'KGN', 38000),
    ('ACC0006', 'WRW', 250000),
    ('ACC0006', 'YRP', 120000),
    ('ACC0021', 'AVP', 668000),
    ('ACC0021', 'BKL', 786000),
    ('ACC0021', 'DNP', 351000),
    ('ACC0021', 'KGN', 353440),
    ('ACC0021', 'MSG', 237158),
    ('ACC0021', 'SRR', 0),
    ('ACC0021', 'WRW', 715000),
    ('ACC0021', 'YRP', 267785),
    ('ACC0035', 'AMM', 7240),
    ('ACC0035', 'BKL', 3000),
    ('ACC0035', 'CDG', 41600),
    ('ACC0035', 'DNP', 26400),
    ('ACC0035', 'HVU', 8500),
    ('ACC0035', 'KGN', 17500),
    ('ACC0035', 'MSG', 10140),
    ('ACC0035', 'SRR', 12840),
    ('ACC0035', 'YRP', 23300),
    ('ACC0057', 'AMM', 132300),
    ('ACC0057', 'AVP', 49300),
    ('ACC0057', 'HVU', 47600),
    ('ACC0057', 'MSG', 27900),
    ('ACC0057', 'SRR', 75300),
    ('ACC0057', 'WRW', 122800),
    ('ACC0057', 'YRP', 127800);
