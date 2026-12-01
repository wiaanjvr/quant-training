CREATE TABLE mandates (
    client_id         TEXT NOT NULL REFERENCES clients (client_id),
    risk_profile      TEXT NOT NULL CHECK (risk_profile IN ('conservative', 'balanced', 'growth')),
    max_equity_weight REAL NOT NULL CHECK (max_equity_weight BETWEEN 0 AND 1),
    signed_on         TEXT NOT NULL,
    PRIMARY KEY (client_id, signed_on)
) STRICT;

INSERT INTO mandates VALUES
    ('C001', 'conservative', 0.35, '2026-11-24'),
    ('C004', 'balanced', 0.6, '2026-11-26');

SELECT * FROM mandates ORDER BY client_id;
