-- The month-end exposure query, as it runs today: each client's exposure in US dollars, by the currency
-- of the securities held, at the end of September 2026. Every position is valued at the last close on or
-- before the month end, and converted at that day's fixing (a dollar is a dollar: there is no USD fixing).

SELECT c.client_id, s.currency,
       ROUND(SUM(pos.quantity
                 * (SELECT p.close FROM prices AS p
                    WHERE p.ticker = pos.ticker AND date(p.date) <= '2026-09-30'
                    ORDER BY date(p.date) DESC LIMIT 1)
                 * COALESCE(fx.usd_per_unit, 1.0)), 2)
           AS exposure_usd
FROM (SELECT account_id, ticker,
             SUM(CASE WHEN type = 'BUY' THEN quantity ELSE -quantity END) AS quantity
      FROM transactions
      WHERE type IN ('BUY', 'SELL') AND substr(date, 1, 10) <= '2026-09-30'
      GROUP BY account_id, ticker) AS pos
JOIN accounts AS a ON a.account_id = pos.account_id
JOIN clients AS c ON c.client_id = a.client_id
JOIN securities AS s ON s.ticker = pos.ticker
LEFT JOIN fx_rates AS fx ON fx.currency = s.currency AND strftime('%Y-%m-%d', fx.date) = '2026-09-30'
WHERE pos.quantity > 0
GROUP BY c.client_id, s.currency
ORDER BY c.client_id, s.currency;
