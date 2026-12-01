-- The adviser screen's two lookups: create the indexes they need, then write the price chart query.
-- Look at the plans first. For example:
--     EXPLAIN QUERY PLAN SELECT transaction_id, date, type, ticker, quantity, price, amount
--     FROM transactions WHERE account_id = 'ACC0021' AND date >= '2026-07-01' AND date < '2026-10-01'
--     ORDER BY date, transaction_id;

-- KGN's September closes, without the moving average yet:
SELECT date, close
FROM prices
WHERE ticker = 'KGN' AND date >= '2026-09-01' AND date < '2026-10-01'
ORDER BY date;
