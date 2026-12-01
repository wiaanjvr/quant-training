-- Each rewrite leaves the indexed column alone on one side of the comparison, so that SQLite can search.

-- 1. A month is a half-open range of text dates: from the first day, up to but not including the first
--    day of the next month. It keeps the deposit stamped '2026-09-30 17:05:00', which BETWEEN
--    '2026-09-01' AND '2026-09-30' would drop.
DROP VIEW IF EXISTS september_statement;
CREATE VIEW september_statement AS
SELECT transaction_id, date, type, ticker, quantity, price, amount
FROM transactions
WHERE account_id = 'ACC0021' AND date >= '2026-09-01' AND date < '2026-10-01'
ORDER BY date, transaction_id;

-- 2. The quarter is a range too. abs(amount) stays: it is not what the index searches by, and it only
--    filters the third quarter's rows once the index has found them.
DROP VIEW IF EXISTS large_cash_movements;
CREATE VIEW large_cash_movements AS
SELECT transaction_id, account_id, date, type, amount, currency
FROM transactions
WHERE date >= '2026-07-01' AND date < '2026-10-01'
  AND type IN ('DEPOSIT', 'WITHDRAWAL')
  AND abs(amount) >= 1000000
ORDER BY date, transaction_id;

-- 3. Tickers are stored in capitals (SELECT COUNT(*) FROM prices WHERE ticker <> upper(ticker) is 0),
--    so upper() changed nothing but the plan.
DROP VIEW IF EXISTS kgn_closes_2026;
CREATE VIEW kgn_closes_2026 AS
SELECT date, close
FROM prices
WHERE ticker = 'KGN' AND date >= '2026-01-01'
ORDER BY date;

SELECT * FROM september_statement;
