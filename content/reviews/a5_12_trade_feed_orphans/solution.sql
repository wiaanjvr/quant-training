-- The relationships test: stg_broker_trades.ticker must exist in securities.ticker.
-- An anti-join returns the children with no parent; cash movements have no ticker and are not failures.
SELECT t.transaction_id, t.ticker
FROM stg_broker_trades AS t
LEFT JOIN securities AS s ON s.ticker = t.ticker
WHERE t.ticker IS NOT NULL
  AND s.ticker IS NULL
ORDER BY t.transaction_id;
