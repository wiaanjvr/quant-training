-- Dev's morning price check: every Technology close beside the previous close and the 20-day average.
-- Both windows are partitioned by ticker, so no company ever borrows another's prices.
-- The WHERE clause removes other sectors only; each Technology company keeps its whole history.
SELECT p.date,
       p.ticker,
       p.close,
       LAG(p.close) OVER by_day                AS prev_close,
       p.close / LAG(p.close) OVER by_day - 1  AS daily_return,
       -- A ROWS frame holds fewer than 20 rows at the start; report the average only once it is full,
       -- as pandas rolling(20).mean() does.
       CASE WHEN COUNT(*) OVER last_20 = 20 THEN AVG(p.close) OVER last_20 END AS avg_20d
FROM prices AS p
JOIN securities AS s ON s.ticker = p.ticker
WHERE s.sector = 'Technology'
WINDOW by_day  AS (PARTITION BY p.ticker ORDER BY p.date),
       last_20 AS (by_day ROWS BETWEEN 19 PRECEDING AND CURRENT ROW)
ORDER BY p.ticker, p.date;
