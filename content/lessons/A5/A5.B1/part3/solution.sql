-- The firm's first research database. Part 1, the reference solution: the schema, the load and the indexes.
-- Keep it, or replace it with your own design.

-- ---------------------------------------------------------------------------------------- the schema

-- One row per company: the firm's own number for it, which never changes, and the facts that belong to the
-- company itself. Tickers live in their own table, because a ticker is borrowed and changes.
CREATE TABLE security_master (
    security_id INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    sector      TEXT NOT NULL,
    currency    TEXT NOT NULL CHECK (currency IN ('USD', 'GBP', 'EUR', 'ZAR')),
    listed      TEXT NOT NULL
) STRICT;

-- Each ticker a security has used, for a half-open period [valid_from, valid_to); NULL valid_to: in use.
CREATE TABLE ticker_history (
    security_id INTEGER NOT NULL REFERENCES security_master (security_id),
    ticker      TEXT NOT NULL,
    valid_from  TEXT NOT NULL,
    valid_to    TEXT,
    PRIMARY KEY (ticker, valid_from),
    CHECK (valid_to IS NULL OR valid_to > valid_from)
) STRICT;
CREATE UNIQUE INDEX one_current_ticker_per_security ON ticker_history (security_id) WHERE valid_to IS NULL;
CREATE UNIQUE INDEX one_security_per_current_ticker ON ticker_history (ticker) WHERE valid_to IS NULL;

-- One close per security per business day, keyed by the security, not by the ticker printed on the feed.
-- The key leads with the security and ends with the date, so "one security's last close on or before a day"
-- is a search of the key itself; WITHOUT ROWID stores the rows in that order.
CREATE TABLE price_history (
    security_id INTEGER NOT NULL REFERENCES security_master (security_id),
    date        TEXT NOT NULL,
    close       REAL NOT NULL CHECK (close > 0),
    volume      INTEGER NOT NULL CHECK (volume >= 0),
    PRIMARY KEY (security_id, date)
) STRICT, WITHOUT ROWID;

-- Every version of a security's annual figures, each known from the day it arrived until the day the next
-- version of the same year arrived. A restatement closes the current version and adds a row.
CREATE TABLE fundamentals_pit (
    security_id        INTEGER NOT NULL REFERENCES security_master (security_id),
    fiscal_year        INTEGER NOT NULL,
    basis              TEXT NOT NULL CHECK (basis IN ('as_reported', 'restated')),
    known_from         TEXT NOT NULL,
    known_to           TEXT,
    revenue_m          REAL NOT NULL CHECK (revenue_m >= 0),
    ebitda_m           REAL NOT NULL,
    net_income_m       REAL NOT NULL,
    total_assets_m     REAL NOT NULL,
    total_equity_m     REAL NOT NULL,
    total_debt_m       REAL NOT NULL,
    free_cash_flow_m   REAL NOT NULL,
    shares_m           REAL NOT NULL CHECK (shares_m > 0),
    dividend_per_share REAL NOT NULL CHECK (dividend_per_share >= 0),
    PRIMARY KEY (security_id, fiscal_year, known_from),
    CHECK (known_to IS NULL OR known_to > known_from)
) STRICT;
CREATE UNIQUE INDEX one_current_version ON fundamentals_pit (security_id, fiscal_year) WHERE known_to IS NULL;
CREATE UNIQUE INDEX one_original_report ON fundamentals_pit (security_id, fiscal_year) WHERE basis = 'as_reported';

-- The one index the lookups need that no key provides: a currency's latest rate on or before a day. The key
-- of fx_rates leads with the date, so without this the lookup can narrow by date only.
CREATE INDEX fx_rates_by_currency ON fx_rates (currency, date);

-- ------------------------------------------------------------------------------------------- the load

-- The legacy list holds a row for every ticker the vendor ever sent. A company is a row whose ticker is
-- still in use, that is, one no change has replaced. Numbered in ticker order.
INSERT INTO security_master (security_id, name, sector, currency, listed)
SELECT ROW_NUMBER() OVER (ORDER BY ticker), name, sector, currency, listed
FROM securities
WHERE ticker NOT IN (SELECT old_ticker FROM ticker_changes);

-- Walk each company's changes backwards from today's ticker: a change whose new ticker is the one we hold
-- tells us the ticker before it, and the day it stopped. A company may have changed more than once.
WITH RECURSIVE today (security_id, ticker, listed) AS (
    SELECT ROW_NUMBER() OVER (ORDER BY ticker), ticker, listed  -- the same numbering as the master
    FROM securities
    WHERE ticker NOT IN (SELECT old_ticker FROM ticker_changes)
),
chain (security_id, ticker, valid_to) AS (
    SELECT security_id, ticker, NULL FROM today
    UNION ALL
    SELECT c.security_id, tc.old_ticker, tc.effective
    FROM chain AS c
    JOIN ticker_changes AS tc
      ON tc.new_ticker = c.ticker
     AND tc.effective < COALESCE(c.valid_to, '9999-12-31')
)
INSERT INTO ticker_history (security_id, ticker, valid_from, valid_to)
SELECT c.security_id, c.ticker,
       -- A ticker starts where the one before it stopped; the first starts on the listing date.
       COALESCE(LEAD(c.valid_to) OVER (PARTITION BY c.security_id
                                       ORDER BY COALESCE(c.valid_to, '9999-12-31') DESC), t.listed),
       c.valid_to
FROM chain AS c
JOIN today AS t ON t.security_id = c.security_id;

-- Each close belongs to whichever security used the ticker on that day.
INSERT INTO price_history (security_id, date, close, volume)
SELECT th.security_id, p.date, p.close, p.volume
FROM prices AS p
JOIN ticker_history AS th
  ON th.ticker = p.ticker
 AND th.valid_from <= p.date
 AND (th.valid_to IS NULL OR p.date < th.valid_to);

-- Each document belongs to whichever security used its ticker on the day it arrived. Versions are numbered
-- per security and year, never per ticker: Arden's 2024 report and its restatement carry different tickers.
INSERT INTO fundamentals_pit (security_id, fiscal_year, basis, known_from, known_to, revenue_m, ebitda_m,
                              net_income_m, total_assets_m, total_equity_m, total_debt_m, free_cash_flow_m,
                              shares_m, dividend_per_share)
SELECT th.security_id, f.fiscal_year,
       CASE WHEN ROW_NUMBER() OVER versions = 1 THEN 'as_reported' ELSE 'restated' END,
       f.received_on,
       LEAD(f.received_on) OVER versions,
       f.revenue_m, f.ebitda_m, f.net_income_m, f.total_assets_m, f.total_equity_m, f.total_debt_m,
       f.free_cash_flow_m, f.shares_m, f.dividend_per_share
FROM filings AS f
JOIN ticker_history AS th
  ON th.ticker = f.ticker
 AND th.valid_from <= f.received_on
 AND (th.valid_to IS NULL OR f.received_on < th.valid_to)
WINDOW versions AS (PARTITION BY th.security_id, f.fiscal_year ORDER BY f.received_on);

-- ----------------------------------------------------------------------------------- Screener v2

-- The screen as a view: the universe ranked for the day in `parameters`, with every rule of Screener v1.
CREATE VIEW screener_v2 AS
WITH day AS (
    SELECT as_of FROM parameters
),
-- 1. The universe as it stood on the day: the ticker in use, the last close, and the newest accounts the firm
--    had received, as they stood then. Nothing that arrived later can reach these rows.
universe AS (
    SELECT th.ticker, m.security_id, m.name, m.sector,
           p.close, f.fiscal_year, f.net_income_m, f.total_equity_m, f.free_cash_flow_m,
           p.close * f.shares_m AS market_cap_m
    FROM security_master AS m
    CROSS JOIN day AS d
    JOIN ticker_history AS th
      ON th.security_id = m.security_id
     AND th.valid_from <= d.as_of
     AND (th.valid_to IS NULL OR d.as_of < th.valid_to)
    LEFT JOIN price_history AS p
      ON p.security_id = m.security_id
     AND p.date = (SELECT MAX(p2.date) FROM price_history AS p2
                   WHERE p2.security_id = m.security_id AND p2.date <= d.as_of)
    LEFT JOIN fundamentals_pit AS f
      ON f.security_id = m.security_id
     AND f.known_from <= d.as_of
     AND (f.known_to IS NULL OR d.as_of < f.known_to)
     AND f.fiscal_year = (SELECT MAX(f2.fiscal_year) FROM fundamentals_pit AS f2
                          WHERE f2.security_id = m.security_id AND f2.known_from <= d.as_of)
),
-- 2. The three metrics, undefined (NULL) where they mean nothing, as Screener v1 defines them.
metrics AS (
    SELECT security_id, ticker, name, sector, fiscal_year,
           CASE WHEN net_income_m > 0 THEN market_cap_m / net_income_m END AS pe,
           CASE WHEN market_cap_m > 0 THEN free_cash_flow_m / market_cap_m END AS fcf_yield,
           CASE WHEN total_equity_m > 0 THEN net_income_m / total_equity_m END AS roe
    FROM universe
),
-- 3. One row per security and metric, with the direction in which the metric is better.
long AS (
    SELECT security_id, sector, 'pe' AS metric, -1.0 AS sign, pe AS value FROM metrics WHERE pe IS NOT NULL
    UNION ALL
    SELECT security_id, sector, 'fcf_yield', 1.0, fcf_yield FROM metrics WHERE fcf_yield IS NOT NULL
    UNION ALL
    SELECT security_id, sector, 'roe', 1.0, roe FROM metrics WHERE roe IS NOT NULL
),
-- 4. Winsorising bounds: each metric's 5th and 95th percentiles across the whole universe, by linear
--    interpolation between the two values either side of position q x (n - 1), counting from zero.
ordered AS (
    SELECT metric, value,
           ROW_NUMBER() OVER (PARTITION BY metric ORDER BY value) - 1 AS k,
           COUNT(*) OVER (PARTITION BY metric) AS n
    FROM long
),
bounds AS (
    SELECT metric,
           SUM(CASE WHEN k = CAST(0.05 * (n - 1) AS INTEGER)
                    THEN value * (1 - (0.05 * (n - 1) - CAST(0.05 * (n - 1) AS INTEGER))) ELSE 0 END)
         + SUM(CASE WHEN k = CAST(0.05 * (n - 1) AS INTEGER) + 1
                    THEN value * (0.05 * (n - 1) - CAST(0.05 * (n - 1) AS INTEGER)) ELSE 0 END) AS low,
           SUM(CASE WHEN k = CAST(0.95 * (n - 1) AS INTEGER)
                    THEN value * (1 - (0.95 * (n - 1) - CAST(0.95 * (n - 1) AS INTEGER))) ELSE 0 END)
         + SUM(CASE WHEN k = CAST(0.95 * (n - 1) AS INTEGER) + 1
                    THEN value * (0.95 * (n - 1) - CAST(0.95 * (n - 1) AS INTEGER)) ELSE 0 END) AS high
    FROM ordered
    GROUP BY metric
),
clipped AS (
    SELECT l.security_id, l.sector, l.metric, l.sign,
           MIN(MAX(l.value, b.low), b.high) AS value
    FROM long AS l
    JOIN bounds AS b ON b.metric = l.metric
),
-- 5. Standardise within the sector: the sector's mean and sample standard deviation of the clipped values.
sector_stats AS (
    SELECT security_id, sector, metric, sign, value,
           AVG(value) OVER (PARTITION BY metric, sector) AS mean,
           COUNT(*) OVER (PARTITION BY metric, sector) AS n
    FROM clipped
),
spread AS (
    SELECT security_id, metric, sign, value, mean,
           -- SQLite has no standard deviation aggregate: the sample one, from its definition.
           CASE WHEN n > 1
                THEN sqrt(SUM((value - mean) * (value - mean)) OVER (PARTITION BY metric, sector) / (n - 1))
           END AS sd
    FROM sector_stats
),
-- 6. The score: the signed z-scores averaged, and only for a company with all three.
scores AS (
    SELECT security_id,
           CASE WHEN COUNT(CASE WHEN sd > 0 THEN 1 END) = 3
                THEN SUM(sign * (value - mean) / sd) / 3 END AS score
    FROM spread
    GROUP BY security_id
)
SELECT m.ticker, m.name, m.sector, m.fiscal_year, m.pe, m.fcf_yield, m.roe, s.score
FROM metrics AS m
LEFT JOIN scores AS s ON s.security_id = m.security_id;

-- Highest score first, equal scores by ticker, then the companies with no score, by ticker.
SELECT ticker, name, sector, fiscal_year, pe, fcf_yield, roe, score
FROM screener_v2
ORDER BY score IS NULL, score DESC, ticker;
