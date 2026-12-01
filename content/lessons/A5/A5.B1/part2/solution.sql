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
-- The key (security_id, date) serves "one security's history"; the index on date serves "every security
-- on one day". WITHOUT ROWID stores the rows in key order, so a security's history is read in one pass.
CREATE TABLE price_history (
    security_id INTEGER NOT NULL REFERENCES security_master (security_id),
    date        TEXT NOT NULL,
    close       REAL NOT NULL CHECK (close > 0),
    volume      INTEGER NOT NULL CHECK (volume >= 0),
    PRIMARY KEY (security_id, date)
) STRICT, WITHOUT ROWID;
CREATE INDEX price_history_by_date ON price_history (date);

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

-- ------------------------------------------------------------------------- the committee's questions

-- Positions as at the committee date, rebuilt from the trades: each trade belongs to whichever security
-- used its ticker on the trade date. A position that has been sold down to nothing is not a position.
CREATE VIEW positions_as_at AS
SELECT t.account_id,
       th.security_id,
       SUM(CASE t.type WHEN 'BUY' THEN t.quantity ELSE -t.quantity END) AS quantity
FROM transactions AS t
JOIN ticker_history AS th
  ON th.ticker = t.ticker
 AND th.valid_from <= t.date
 AND (th.valid_to IS NULL OR t.date < th.valid_to)
WHERE t.type IN ('BUY', 'SELL')
  AND t.date <= (SELECT as_of FROM parameters)
GROUP BY t.account_id, th.security_id
HAVING SUM(CASE t.type WHEN 'BUY' THEN t.quantity ELSE -t.quantity END) <> 0;

-- Each position valued in US dollars: its last close on or before the day, at the last rate on or before
-- the day. A dollar is worth one dollar; any other currency without a rate stays unvalued (NULL).
CREATE VIEW position_values AS
SELECT a.client_id,
       pos.account_id,
       pos.security_id,
       pos.quantity,
       pos.quantity * p.close
         * CASE WHEN m.currency = 'USD' THEN 1.0
                ELSE (SELECT fx.usd_per_unit FROM fx_rates AS fx
                      WHERE fx.currency = m.currency AND fx.date <= (SELECT as_of FROM parameters)
                      ORDER BY fx.date DESC LIMIT 1) END AS value_usd
FROM positions_as_at AS pos
JOIN accounts AS a ON a.account_id = pos.account_id
JOIN security_master AS m ON m.security_id = pos.security_id
JOIN price_history AS p
  ON p.security_id = pos.security_id
 AND p.date = (SELECT MAX(p2.date) FROM price_history AS p2
               WHERE p2.security_id = pos.security_id AND p2.date <= (SELECT as_of FROM parameters));

-- The ticker each security traded under on the committee date.
CREATE VIEW ticker_as_at AS
SELECT security_id, ticker
FROM ticker_history
WHERE valid_from <= (SELECT as_of FROM parameters)
  AND (valid_to IS NULL OR (SELECT as_of FROM parameters) < valid_to);

-- Q1. Each family's exposure by sector, split by the currency the securities are listed in, in US dollars.
CREATE VIEW committee_exposure AS
SELECT v.client_id,
       m.sector,
       ROUND(TOTAL(CASE WHEN m.currency = 'USD' THEN v.value_usd END), 2) AS usd,
       ROUND(TOTAL(CASE WHEN m.currency = 'GBP' THEN v.value_usd END), 2) AS gbp,
       ROUND(TOTAL(CASE WHEN m.currency = 'EUR' THEN v.value_usd END), 2) AS eur,
       ROUND(TOTAL(CASE WHEN m.currency = 'ZAR' THEN v.value_usd END), 2) AS zar,
       ROUND(SUM(v.value_usd), 2) AS total
FROM position_values AS v
JOIN security_master AS m ON m.security_id = v.security_id
GROUP BY v.client_id, m.sector;

-- Q2. Each company's rank within its sector on P/E at every calendar quarter end up to the committee date,
-- on the price of the day and the newest accounts the firm had received by then, as they stood then.
CREATE VIEW committee_valuation_rank AS
WITH RECURSIVE quarter_ends (quarter_end) AS (
    SELECT '2023-12-31'
    UNION ALL
    SELECT date(quarter_end, '+1 day', '+3 months', '-1 day')
    FROM quarter_ends
    WHERE date(quarter_end, '+1 day', '+3 months', '-1 day') <= (SELECT as_of FROM parameters)
),
valued AS (
    SELECT q.quarter_end,
           th.ticker,
           m.sector,
           f.fiscal_year,
           CASE WHEN f.net_income_m > 0
                THEN p.close * f.shares_m / f.net_income_m END AS pe
    FROM quarter_ends AS q
    CROSS JOIN security_master AS m
    JOIN ticker_history AS th
      ON th.security_id = m.security_id
     AND th.valid_from <= q.quarter_end
     AND (th.valid_to IS NULL OR q.quarter_end < th.valid_to)
    LEFT JOIN price_history AS p
      ON p.security_id = m.security_id
     AND p.date = (SELECT MAX(p2.date) FROM price_history AS p2
                   WHERE p2.security_id = m.security_id AND p2.date <= q.quarter_end)
    LEFT JOIN fundamentals_pit AS f
      ON f.security_id = m.security_id
     AND f.known_from <= q.quarter_end
     AND (f.known_to IS NULL OR q.quarter_end < f.known_to)
     AND f.fiscal_year = (SELECT MAX(f2.fiscal_year) FROM fundamentals_pit AS f2
                          WHERE f2.security_id = m.security_id AND f2.known_from <= q.quarter_end)
    WHERE (SELECT as_of FROM parameters) >= '2023-12-31'
)
SELECT quarter_end, ticker, sector, fiscal_year, pe,
       -- A company without a P/E is not ranked, and must not take a place from those that have one:
       -- RANK puts NULL first in SQLite, so the undefined ones are ranked in a partition of their own.
       CASE WHEN pe IS NOT NULL
            THEN RANK() OVER (PARTITION BY quarter_end, sector, pe IS NULL ORDER BY pe) END AS sector_rank
FROM valued;

-- Q3. Month-on-month price returns: each month's last close against the previous month's, per security.
-- Partitioned by security, so a change of ticker does not break the chain.
CREATE VIEW committee_monthly_returns AS
WITH month_ends AS (
    SELECT security_id, strftime('%Y-%m', date) AS month, MAX(date) AS last_date
    FROM price_history
    WHERE date < date((SELECT as_of FROM parameters), '+1 day', 'start of month')
    GROUP BY security_id, strftime('%Y-%m', date)
)
SELECT me.month,
       th.ticker,
       p.close,
       p.close / LAG(p.close) OVER (PARTITION BY me.security_id ORDER BY me.month) - 1 AS monthly_return
FROM month_ends AS me
JOIN price_history AS p ON p.security_id = me.security_id AND p.date = me.last_date
JOIN ticker_history AS th
  ON th.security_id = me.security_id
 AND th.valid_from <= me.last_date
 AND (th.valid_to IS NULL OR me.last_date < th.valid_to);

-- Q4. Single-name limit: any security worth more than 10% of a family's assets with the firm on the day,
-- positions and cash together. Cash is every amount booked up to the day, in the account's currency.
CREATE VIEW committee_limit_breaches AS
WITH cash AS (
    SELECT a.client_id,
           SUM(t.amount
               * CASE WHEN a.currency = 'USD' THEN 1.0
                      ELSE (SELECT fx.usd_per_unit FROM fx_rates AS fx
                            WHERE fx.currency = a.currency AND fx.date <= (SELECT as_of FROM parameters)
                            ORDER BY fx.date DESC LIMIT 1) END) AS cash_usd
    FROM transactions AS t
    JOIN accounts AS a ON a.account_id = t.account_id
    WHERE t.date <= (SELECT as_of FROM parameters)
    GROUP BY a.client_id
),
by_name AS (
    SELECT client_id, security_id, SUM(value_usd) AS value_usd
    FROM position_values
    GROUP BY client_id, security_id
),
families AS (
    SELECT i.client_id, i.invested_usd + COALESCE(c.cash_usd, 0) AS family_value_usd
    FROM (SELECT client_id, SUM(value_usd) AS invested_usd FROM by_name GROUP BY client_id) AS i
    LEFT JOIN cash AS c ON c.client_id = i.client_id
)
SELECT b.client_id,
       t.ticker,
       ROUND(b.value_usd, 2) AS value_usd,
       ROUND(f.family_value_usd, 2) AS family_value_usd,
       ROUND(b.value_usd / f.family_value_usd, 4) AS weight
FROM by_name AS b
JOIN families AS f ON f.client_id = b.client_id
JOIN ticker_as_at AS t ON t.security_id = b.security_id
WHERE b.value_usd > 0.10 * f.family_value_usd;

-- Q5. The control: positions replayed from every trade against the holdings book, which records positions at
-- the close of 30 October 2026. Every row is a break; the list should be empty.
CREATE VIEW committee_position_breaks AS
WITH replayed AS (
    SELECT t.account_id, th.security_id,
           SUM(CASE t.type WHEN 'BUY' THEN t.quantity ELSE -t.quantity END) AS quantity
    FROM transactions AS t
    JOIN ticker_history AS th
      ON th.ticker = t.ticker
     AND th.valid_from <= t.date
     AND (th.valid_to IS NULL OR t.date < th.valid_to)
    WHERE t.type IN ('BUY', 'SELL') AND t.date <= '2026-10-30'
    GROUP BY t.account_id, th.security_id
    HAVING SUM(CASE t.type WHEN 'BUY' THEN t.quantity ELSE -t.quantity END) <> 0
),
book AS (
    SELECT h.account_id, th.security_id, h.quantity
    FROM holdings AS h
    JOIN ticker_history AS th
      ON th.ticker = h.ticker
     AND th.valid_from <= '2026-10-30'
     AND (th.valid_to IS NULL OR '2026-10-30' < th.valid_to)
)
SELECT COALESCE(r.account_id, b.account_id) AS account_id,
       th.ticker,
       r.quantity AS replayed_quantity,
       b.quantity AS book_quantity
FROM replayed AS r
FULL OUTER JOIN book AS b ON b.account_id = r.account_id AND b.security_id = r.security_id
JOIN ticker_history AS th
  ON th.security_id = COALESCE(r.security_id, b.security_id)
 AND th.valid_from <= '2026-10-30'
 AND (th.valid_to IS NULL OR '2026-10-30' < th.valid_to)
WHERE r.quantity IS NULL OR b.quantity IS NULL OR r.quantity <> b.quantity;

-- The pack's first page.
SELECT * FROM committee_limit_breaches ORDER BY client_id, weight DESC;
