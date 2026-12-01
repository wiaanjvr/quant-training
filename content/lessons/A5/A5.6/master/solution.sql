-- Point-in-time fundamentals: every version the firm received, each with the period during which it
-- was what the firm knew. A restatement closes the current version and adds a row; nothing is overwritten.

CREATE TABLE fundamentals_pit (
    security_id    INTEGER NOT NULL REFERENCES securities (security_id),
    fiscal_year    INTEGER NOT NULL,
    basis          TEXT NOT NULL CHECK (basis IN ('as_reported', 'restated')),
    known_from     TEXT NOT NULL,                -- the day the document arrived, inclusive
    known_to       TEXT,                         -- the day the next version arrived; NULL while current
    revenue_m      REAL NOT NULL CHECK (revenue_m >= 0),
    net_income_m   REAL NOT NULL,
    total_equity_m REAL NOT NULL,
    PRIMARY KEY (security_id, fiscal_year, known_from),
    CHECK (known_to IS NULL OR known_to > known_from)
) STRICT;

-- One current version, and one original report, per security and fiscal year.
CREATE UNIQUE INDEX one_current_version ON fundamentals_pit (security_id, fiscal_year) WHERE known_to IS NULL;
CREATE UNIQUE INDEX one_original_report ON fundamentals_pit (security_id, fiscal_year) WHERE basis = 'as_reported';

-- Each version is known until the next one for the same security and fiscal year arrives.
INSERT INTO fundamentals_pit
    (security_id, fiscal_year, basis, known_from, known_to, revenue_m, net_income_m, total_equity_m)
SELECT security_id, fiscal_year,
       CASE WHEN ROW_NUMBER() OVER versions = 1 THEN 'as_reported' ELSE 'restated' END,
       received_on,
       LEAD(received_on) OVER versions,
       revenue_m, net_income_m, total_equity_m
FROM filings
WINDOW versions AS (PARTITION BY security_id, fiscal_year ORDER BY received_on);

-- What did the firm know on 24 April 2025, the day of the committee?
WITH known_then AS (
    SELECT *
    FROM fundamentals_pit
    WHERE known_from <= '2025-04-24'
      AND (known_to IS NULL OR '2025-04-24' < known_to)
),
latest_year AS (
    SELECT known_then.*,
           ROW_NUMBER() OVER (PARTITION BY security_id ORDER BY fiscal_year DESC) AS recency
    FROM known_then
)
SELECT s.name, l.fiscal_year, l.basis, l.known_from, l.revenue_m, l.net_income_m, l.total_equity_m
FROM latest_year AS l
JOIN securities AS s ON s.security_id = l.security_id
WHERE l.recency = 1
ORDER BY s.name;
