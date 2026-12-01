SELECT s.ticker, s.name, s.currency
FROM securities AS s
WHERE NOT EXISTS (
    SELECT 1
    FROM transactions AS t
    WHERE t.ticker = s.ticker
      AND t.type = 'BUY'
      AND t.date >= '2026-07-01'
)
ORDER BY s.ticker;
