-- Every household in the register: the accounts it reaches and its attributable value in its own currency,
-- at 30 October 2026 values. Safe against loops in the register and against deep structures.

WITH RECURSIVE
-- One row per route, for every household at once. The path lists every entity on the route between
-- slashes, so that '/OFT/' can never be mistaken for part of a longer id.
walk(household_id, entity_id, share, depth, path) AS (
    SELECT h.entity_id, o.owned_id, o.percent / 100.0, 1,
           '/' || h.entity_id || '/' || o.owned_id || '/'
    FROM entities AS h
    JOIN ownership AS o ON o.owner_id = h.entity_id
    WHERE h.kind = 'household'
    UNION ALL
    SELECT w.household_id, o.owned_id, w.share * o.percent / 100.0, w.depth + 1,
           w.path || o.owned_id || '/'
    FROM walk AS w
    JOIN ownership AS o ON o.owner_id = w.entity_id
    WHERE instr(w.path, '/' || o.owned_id || '/') = 0   -- never re-enter an entity already on this route
      AND w.depth < 50                                   -- the seatbelt, should the path test ever fail
),
effective AS (
    SELECT household_id, entity_id, SUM(share) AS share
    FROM walk
    GROUP BY household_id, entity_id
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
),
attributable AS (
    SELECT e.household_id, ea.account_id, e.share * v.value_usd AS value_usd
    FROM effective AS e
    JOIN entity_accounts AS ea ON ea.entity_id = e.entity_id
    JOIN valued AS v ON v.account_id = ea.account_id
)
SELECT h.entity_id                     AS household_id,
       h.name                          AS household,
       h.base_currency,
       COUNT(DISTINCT at.account_id)   AS accounts,
       ROUND(COALESCE(SUM(at.value_usd), 0)
             / CASE WHEN h.base_currency = 'USD' THEN 1.0
                    ELSE (SELECT fx.usd_per_unit
                          FROM fx_rates AS fx
                          WHERE fx.currency = h.base_currency
                            AND fx.date = '2026-10-30')
               END, 2)                 AS value_base
FROM entities AS h
LEFT JOIN attributable AS at ON at.household_id = h.entity_id
WHERE h.kind = 'household'
GROUP BY h.entity_id, h.name, h.base_currency
ORDER BY h.entity_id;
