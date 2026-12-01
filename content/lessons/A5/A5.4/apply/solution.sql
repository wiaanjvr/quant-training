-- The Okafor look-through: every account the household reaches, its effective share and value in US dollars.

WITH RECURSIVE
-- One row per route: the entity reached, the share along this route, and how deep it is.
walk(entity_id, share, depth) AS (
    SELECT owned_id, percent / 100.0, 1
    FROM ownership
    WHERE owner_id = 'OKF'
    UNION ALL                                   -- ALL: two routes to one entity are two rows, not a duplicate
    SELECT o.owned_id, w.share * o.percent / 100.0, w.depth + 1
    FROM walk AS w
    JOIN ownership AS o ON o.owner_id = w.entity_id
    WHERE w.depth < 30                          -- a guard: no real structure is this deep
),
-- Routes added up: the household's effective share of each entity.
effective AS (
    SELECT entity_id, SUM(share) AS effective_share
    FROM walk
    GROUP BY entity_id
),
held AS (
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
           (COALESCE(held.holdings_local, 0) + COALESCE(cash.cash_local, 0))
               * CASE WHEN a.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END AS value_usd
    FROM accounts AS a
    LEFT JOIN held ON held.account_id = a.account_id
    LEFT JOIN cash ON cash.account_id = a.account_id
    LEFT JOIN fx_rates AS fx
           ON fx.currency = a.currency
          AND fx.date = '2026-10-30'
)
SELECT ea.account_id,
       ea.entity_id                                AS holder_id,
       ROUND(e.effective_share, 6)                 AS effective_share,
       ROUND(v.value_usd, 2)                       AS value_usd,
       ROUND(e.effective_share * v.value_usd, 2)   AS attributable_usd
FROM effective AS e
JOIN entity_accounts AS ea ON ea.entity_id = e.entity_id
JOIN valued AS v ON v.account_id = ea.account_id
ORDER BY ea.account_id;
