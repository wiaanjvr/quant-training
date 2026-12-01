-- A corner of the old research sheet: Kimber Paper's details repeated on every row.
CREATE TABLE coverage_sheet (
    ticker      TEXT,
    company     TEXT,
    sector      TEXT,
    analyst     TEXT,
    fiscal_year INTEGER,
    revenue_m   REAL
);
INSERT INTO coverage_sheet VALUES
    ('KMP', 'Kimber Paper', 'Basic Materials', 'Freya Halvorsen', 2023, 2467.13),
    ('KMP', 'Kimber Paper', 'Basic Materials', 'Freya Halvorsen', 2024, 2472.85),
    ('KMP', 'Kimber Paper', 'Basic Materials', 'Freya Halvorsen', 2025, 2495.71),
    ('GRB', 'Garrowby Bank', 'Financials', 'Kwame Asante', 2024, 27872.43),
    ('GRB', 'Garrowby Bank', 'Financials', 'Kwame Asante', 2025, 29004.78);

-- The same facts, normalised, with keys and a foreign key.
CREATE TABLE companies (
    ticker  TEXT NOT NULL PRIMARY KEY,
    company TEXT NOT NULL,
    sector  TEXT NOT NULL
) STRICT;
INSERT INTO companies VALUES
    ('KMP', 'Kimber Paper', 'Materials'),
    ('GRB', 'Garrowby Bank', 'Financials');

CREATE TABLE results (
    ticker      TEXT NOT NULL REFERENCES companies (ticker),
    fiscal_year INTEGER NOT NULL,
    revenue_m   REAL NOT NULL CHECK (revenue_m >= 0),
    PRIMARY KEY (ticker, fiscal_year)
) STRICT;
INSERT INTO results VALUES
    ('KMP', 2023, 2467.13), ('KMP', 2024, 2472.85), ('KMP', 2025, 2495.71),
    ('GRB', 2024, 27872.43), ('GRB', 2025, 29004.78);

-- Net income for fiscal 2024, with every version the firm received and when.
CREATE TABLE fundamentals_history (
    ticker       TEXT NOT NULL,
    fiscal_year  INTEGER NOT NULL,
    basis        TEXT NOT NULL,
    known_from   TEXT NOT NULL,
    known_to     TEXT,
    net_income_m REAL NOT NULL
) STRICT;
INSERT INTO fundamentals_history VALUES
    ('GRB', 2024, 'as_reported', '2025-03-13', NULL, 5041.6),
    ('KMP', 2024, 'as_reported', '2025-03-20', '2025-11-04', 341.95),
    ('KMP', 2024, 'restated', '2025-11-04', NULL, 303.31);
