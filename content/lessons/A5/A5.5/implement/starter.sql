-- Dev's morning price check: every Technology close beside the previous close and the 20-day average.
-- The rows and columns are in place. prev_close, daily_return and avg_20d are not computed yet.
SELECT p.date,
       p.ticker,
       p.close,
       NULL AS prev_close,
       NULL AS daily_return,
       NULL AS avg_20d
FROM prices AS p
JOIN securities AS s ON s.ticker = p.ticker
WHERE s.sector = 'Technology'
ORDER BY p.ticker, p.date;
