-- Camille's morning pack: three saved queries, as they are today. Rewrite each one so that it returns
-- exactly the same rows and SQLite can search an index for it. The indexes themselves are not yours to change.
-- `DROP VIEW` lets the script replace a view each time it runs.

-- 1. The Nkosi trust's September statement.
DROP VIEW IF EXISTS september_statement;
CREATE VIEW september_statement AS
SELECT transaction_id, date, type, ticker, quantity, price, amount
FROM transactions
WHERE account_id = 'ACC0021' AND strftime('%Y-%m', date) = '2026-09'
ORDER BY date, transaction_id;

-- 2. Ingrid's list of large cash movements in the third quarter.
DROP VIEW IF EXISTS large_cash_movements;
CREATE VIEW large_cash_movements AS
SELECT transaction_id, account_id, date, type, amount, currency
FROM transactions
WHERE type IN ('DEPOSIT', 'WITHDRAWAL')
  AND abs(amount) >= 1000000
  AND substr(date, 1, 7) BETWEEN '2026-07' AND '2026-09'
ORDER BY date, transaction_id;

-- 3. Tobias's chart of Kelso Gas Networks this year.
DROP VIEW IF EXISTS kgn_closes_2026;
CREATE VIEW kgn_closes_2026 AS
SELECT date, close
FROM prices
WHERE upper(ticker) = 'KGN' AND date >= '2026-01-01'
ORDER BY date;

EXPLAIN QUERY PLAN SELECT * FROM september_statement;
