-- The adviser's price chart asks for one security's closes over a month.
-- EXPLAIN QUERY PLAN does not run the query: it shows how SQLite would find the rows.
-- Read the `detail` column in the Result tab, and especially the parentheses.

EXPLAIN QUERY PLAN
SELECT date, close
FROM prices
WHERE ticker = 'KGN' AND date >= '2026-09-01' AND date < '2026-10-01'
ORDER BY date;
