-- Explore: window functions on the firm's own database. Nothing here is graded.
-- GROUP BY gives one row per company: the daily detail is folded away.
SELECT ticker,
       COUNT(*)   AS days,
       AVG(close) AS average_close
FROM prices
WHERE ticker IN ('ALD', 'BWS')
  AND date BETWEEN '2026-10-01' AND '2026-10-09'
GROUP BY ticker;
