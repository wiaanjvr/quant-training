-- One value per account at 30 October 2026, in US dollars.
-- Holdings and cash are each reduced to one row per account before they meet, so neither multiplies the other.

WITH held AS (
    SELECT account_id, SUM(market_value) AS holdings_local
    FROM holdings
    GROUP BY account_id
),
cash AS (
    SELECT account_id, SUM(amount) AS cash_local
    FROM transactions
    GROUP BY account_id
),
valued AS (
    SELECT a.account_id,
           a.client_id,
           COALESCE(held.holdings_local, 0)
               * CASE WHEN a.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END AS holdings_usd,
           COALESCE(cash.cash_local, 0)
               * CASE WHEN a.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END AS cash_usd
    FROM accounts AS a
    LEFT JOIN held ON held.account_id = a.account_id
    LEFT JOIN cash ON cash.account_id = a.account_id
    LEFT JOIN fx_rates AS fx
           ON fx.currency = a.currency
          AND fx.date = '2026-10-30'
)
SELECT v.account_id,
       v.client_id,
       ROUND(v.holdings_usd, 2)              AS holdings_usd,
       ROUND(v.cash_usd, 2)                  AS cash_usd,
       ROUND(v.holdings_usd + v.cash_usd, 2) AS value_usd,
       -- A scalar subquery: one number, the whole firm's value, used on every row.
       ROUND((v.holdings_usd + v.cash_usd)
             / (SELECT SUM(holdings_usd + cash_usd) FROM valued), 6) AS share_of_firm,
       -- A correlated EXISTS: true as soon as one purchase or sale since 1 July is found for this account.
       EXISTS (SELECT 1
               FROM transactions AS t
               WHERE t.account_id = v.account_id
                 AND t.type IN ('BUY', 'SELL')
                 AND t.date >= '2026-07-01') AS traded_since_july
FROM valued AS v
ORDER BY v.account_id;
