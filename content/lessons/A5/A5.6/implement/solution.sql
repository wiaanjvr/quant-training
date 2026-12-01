-- The research sheet, normalised: each fact in one place, and the rules enforced by the database.
-- STRICT tables refuse values of the wrong type ('n/a' in a REAL column) and NULL primary keys.

CREATE TABLE analysts (
    analyst_id INTEGER PRIMARY KEY,                 -- an alias for the rowid: numbered automatically
    name       TEXT NOT NULL UNIQUE,
    email      TEXT NOT NULL UNIQUE                 -- third normal form: the email depends on the analyst
) STRICT;

CREATE TABLE companies (
    ticker     TEXT NOT NULL PRIMARY KEY,
    name       TEXT NOT NULL,
    sector     TEXT NOT NULL,                       -- second normal form: depends on the company alone
    currency   TEXT NOT NULL CHECK (currency IN ('USD', 'GBP', 'EUR', 'ZAR')),
    analyst_id INTEGER NOT NULL REFERENCES analysts (analyst_id)
) STRICT;

CREATE TABLE annual_results (
    ticker       TEXT NOT NULL REFERENCES companies (ticker),   -- no ON DELETE CASCADE: results are evidence
    fiscal_year  INTEGER NOT NULL,
    revenue_m    REAL NOT NULL CHECK (revenue_m >= 0),
    net_income_m REAL NOT NULL,                                 -- a loss is negative, and allowed
    PRIMARY KEY (ticker, fiscal_year)
) STRICT;

-- Where the sheet disagrees with itself, the row with the latest fiscal year is right.
-- DESC puts a placeholder row (no fiscal year) last, so it only counts when it is all there is.
INSERT INTO analysts (name, email)
SELECT analyst, analyst_email
FROM (
    SELECT analyst, analyst_email,
           ROW_NUMBER() OVER (PARTITION BY analyst ORDER BY fiscal_year DESC) AS recency
    FROM research_sheet
)
WHERE recency = 1;

INSERT INTO companies (ticker, name, sector, currency, analyst_id)
SELECT latest.ticker, latest.company, latest.sector, latest.currency, a.analyst_id
FROM (
    SELECT UPPER(TRIM(ticker)) AS ticker, company, sector, currency, analyst,
           ROW_NUMBER() OVER (PARTITION BY UPPER(TRIM(ticker)) ORDER BY fiscal_year DESC) AS recency
    FROM research_sheet
) AS latest
JOIN analysts AS a ON a.name = latest.analyst
WHERE latest.recency = 1;

-- One row per company per fiscal year: DISTINCT drops the row that was typed in twice,
-- and the placeholder row (no fiscal year) is a company without results, not a result.
INSERT INTO annual_results (ticker, fiscal_year, revenue_m, net_income_m)
SELECT DISTINCT UPPER(TRIM(ticker)), fiscal_year, revenue_m, net_income_m
FROM research_sheet
WHERE fiscal_year IS NOT NULL;

SELECT c.ticker, c.name, c.sector, a.name AS analyst, COUNT(r.fiscal_year) AS years
FROM companies AS c
JOIN analysts AS a ON a.analyst_id = c.analyst_id
LEFT JOIN annual_results AS r ON r.ticker = c.ticker
GROUP BY c.ticker, c.name, c.sector, a.name
ORDER BY c.ticker;
