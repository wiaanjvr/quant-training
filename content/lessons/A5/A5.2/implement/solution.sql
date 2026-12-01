-- One row per position: accounts and securities are many-to-one lookups, and fx_rates is one as well
-- because the join names its whole key (currency and date). It is a LEFT JOIN because fx_rates has no USD
-- row: a dollar is worth one dollar, so the missing rate is 1.0.
SELECT h.account_id,
       h.ticker,
       s.name,
       a.currency,
       h.market_value,
       COALESCE(f.usd_per_unit, 1.0)                  AS usd_per_unit,
       h.market_value * COALESCE(f.usd_per_unit, 1.0) AS market_value_usd
FROM holdings AS h
JOIN accounts AS a ON a.account_id = h.account_id
JOIN securities AS s ON s.ticker = h.ticker
LEFT JOIN fx_rates AS f ON f.currency = a.currency AND f.date = '2026-10-30'
WHERE a.client_id = 'C012'
ORDER BY market_value_usd DESC;
