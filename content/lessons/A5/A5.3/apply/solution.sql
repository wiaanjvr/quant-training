-- The partners' pack: each adviser's book in US dollars at the rates of 30 October 2026, split by account
-- currency and by account type. Every column sums the same converted rows; CASE decides which rows count,
-- and ELSE 0 makes "none" a zero rather than a NULL.

SELECT c.adviser,
       ROUND(SUM(h.market_value * CASE WHEN a.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END), 2) AS aum_usd,
       ROUND(SUM(CASE WHEN a.currency = 'USD' THEN h.market_value ELSE 0 END), 2) AS in_usd,
       ROUND(SUM(CASE WHEN a.currency = 'GBP' THEN h.market_value * fx.usd_per_unit ELSE 0 END), 2) AS in_gbp,
       ROUND(SUM(CASE WHEN a.currency = 'EUR' THEN h.market_value * fx.usd_per_unit ELSE 0 END), 2) AS in_eur,
       ROUND(SUM(CASE WHEN a.currency = 'ZAR' THEN h.market_value * fx.usd_per_unit ELSE 0 END), 2) AS in_zar,
       ROUND(SUM(CASE WHEN a.account_type = 'discretionary'
                      THEN h.market_value * CASE WHEN a.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END
                      ELSE 0 END), 2) AS discretionary,
       ROUND(SUM(CASE WHEN a.account_type = 'advisory'
                      THEN h.market_value * CASE WHEN a.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END
                      ELSE 0 END), 2) AS advisory,
       ROUND(SUM(CASE WHEN a.account_type = 'trust'
                      THEN h.market_value * CASE WHEN a.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END
                      ELSE 0 END), 2) AS trust,
       ROUND(SUM(CASE WHEN a.account_type = 'discretionary'
                      THEN h.market_value * CASE WHEN a.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END
                      ELSE 0 END)
             / SUM(h.market_value * CASE WHEN a.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END), 4)
           AS discretionary_share
FROM holdings AS h
JOIN accounts AS a ON a.account_id = h.account_id
JOIN clients  AS c ON c.client_id  = a.client_id
LEFT JOIN fx_rates AS fx
       ON fx.currency = a.currency
      AND fx.date = '2026-10-30'
GROUP BY c.adviser
ORDER BY aum_usd DESC;
