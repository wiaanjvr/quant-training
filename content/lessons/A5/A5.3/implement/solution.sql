-- The adviser page: assets under management at the close of 30 October 2026, in US dollars.
-- One row of the joined table is one holding, so families and accounts are counted as distinct values.

SELECT c.adviser,
       COUNT(DISTINCT c.client_id)  AS families,
       COUNT(DISTINCT a.account_id) AS accounts,
       COUNT(*)                     AS positions,
       ROUND(SUM(h.market_value *
                 CASE WHEN a.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END), 2) AS aum_usd
FROM holdings AS h
JOIN accounts AS a ON a.account_id = h.account_id
JOIN clients  AS c ON c.client_id  = a.client_id
LEFT JOIN fx_rates AS fx
       ON fx.currency = a.currency
      AND fx.date = '2026-10-30'
GROUP BY c.adviser
ORDER BY aum_usd DESC;
