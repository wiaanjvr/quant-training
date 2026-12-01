-- Dev's ticket: the research sheet as three tables. The columns are in place; the rules are not,
-- and no data has been moved yet.
CREATE TABLE analysts (
    analyst_id INTEGER,
    name       TEXT,
    email      TEXT
);

CREATE TABLE companies (
    ticker     TEXT,
    name       TEXT,
    sector     TEXT,
    currency   TEXT,
    analyst_id INTEGER
);

CREATE TABLE annual_results (
    ticker       TEXT,
    fiscal_year  INTEGER,
    revenue_m    REAL,
    net_income_m REAL
);

-- Move the data from research_sheet into the three tables here.

-- Finish with the query Dev asked for. This placeholder only shows what has been loaded.
SELECT * FROM companies;
