-- The security master, as built for Tobias.
CREATE TABLE securities (
    security_id INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    sector      TEXT NOT NULL,
    currency    TEXT NOT NULL CHECK (currency IN ('USD', 'GBP', 'EUR', 'ZAR'))
) STRICT;
INSERT INTO securities VALUES
    (1, 'Garrowby Bank', 'Financials', 'GBP'),
    (2, 'Kimber Paper', 'Materials', 'USD'),
    (3, 'Marlowe Instruments', 'Industrials', 'GBP'),
    (4, 'Merrow Resources', 'Materials', 'GBP');

-- The research table the loader overwrote: one row per security per fiscal year, holding whatever
-- arrived last. Figures in millions of the company's currency.
CREATE TABLE fundamentals_current (
    security_id    INTEGER,
    fiscal_year    INTEGER,
    revenue_m      REAL,
    net_income_m   REAL,
    total_equity_m REAL,
    updated_on     TEXT
);
INSERT INTO fundamentals_current VALUES
    (1, 2023, 26730.6, 4776.6, 51131.49, '2024-03-14'),
    (1, 2024, 27872.43, 5041.6, 52436.21, '2025-03-13'),
    (1, 2025, 29004.78, 5379.13, 53953.16, '2026-03-12'),
    (2, 2023, 2467.13, 328.34, 1075.09, '2024-03-21'),
    (2, 2024, 2472.85, 303.31, 1087.45, '2025-11-04'),
    (2, 2025, 2495.71, 276.6, 1076.26, '2026-03-19'),
    (3, 2023, 598.1, 49.9, 401.8, '2025-02-06'),
    (3, 2024, 655.8, 63.2, 452.1, '2025-05-08'),
    (3, 2025, 701.3, 70.45, 498.75, '2026-04-09'),
    (4, 2025, 188.2, 21.35, 240.6, '2026-04-23');

-- The archive: every annual report and restatement, as received, with the date it arrived.
CREATE TABLE filings (
    filing_id      INTEGER PRIMARY KEY,
    security_id    INTEGER,
    fiscal_year    INTEGER,
    received_on    TEXT,
    document       TEXT,
    revenue_m      REAL,
    net_income_m   REAL,
    total_equity_m REAL
);
INSERT INTO filings VALUES
    (1, 1, 2023, '2024-03-14', 'annual report', 26730.6, 4776.6, 51131.49),
    (2, 2, 2023, '2024-03-21', 'annual report', 2467.13, 328.34, 1075.09),
    (3, 3, 2023, '2024-04-11', 'annual report', 612.4, 58.3, 410.2),
    (4, 3, 2023, '2024-09-26', 'restatement', 598.1, 51.7, 403.6),
    (5, 3, 2023, '2025-02-06', 'restatement', 598.1, 49.9, 401.8),
    (6, 1, 2024, '2025-03-13', 'annual report', 27872.43, 5041.6, 52436.21),
    (7, 2, 2024, '2025-03-20', 'annual report', 2472.85, 341.95, 1126.09),
    (8, 3, 2024, '2025-05-08', 'annual report', 655.8, 63.2, 452.1),
    (9, 2, 2024, '2025-11-04', 'restatement', 2472.85, 303.31, 1087.45),
    (10, 1, 2025, '2026-03-12', 'annual report', 29004.78, 5379.13, 53953.16),
    (11, 2, 2025, '2026-03-19', 'annual report', 2495.71, 276.6, 1076.26),
    (12, 3, 2025, '2026-04-09', 'annual report', 701.3, 70.45, 498.75),
    (13, 4, 2025, '2026-04-23', 'annual report', 188.2, 21.35, 240.6);
