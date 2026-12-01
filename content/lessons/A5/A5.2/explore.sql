-- The Pemberton-Hale family (client C004): every position, with the dollar rate of its account's
-- currency on 30 October 2026. fx_rates has no USD row, because a dollar is always one dollar.

SELECT h.account_id, h.ticker, a.currency, h.market_value, f.usd_per_unit,
       h.market_value * COALESCE(f.usd_per_unit, 1.0) AS market_value_usd
FROM holdings AS h
JOIN accounts AS a ON a.account_id = h.account_id
LEFT JOIN fx_rates AS f ON f.currency = a.currency AND f.date = '2026-10-30'
WHERE a.client_id = 'C004'
ORDER BY h.account_id, h.ticker;
