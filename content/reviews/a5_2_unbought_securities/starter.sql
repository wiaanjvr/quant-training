-- Dev's attempt: securities that nobody has bought since 1 July 2026.
SELECT s.ticker, s.name, s.currency
FROM securities AS s
LEFT JOIN transactions AS t ON t.ticker = s.ticker
WHERE t.type = 'BUY'
  AND t.date >= '2026-07-01'
  AND t.transaction_id IS NULL
ORDER BY s.ticker;
