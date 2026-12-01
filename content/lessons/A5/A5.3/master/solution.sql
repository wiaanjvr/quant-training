-- The fee-tier review: families whose segment no longer matches what they hold with the firm, and what
-- moving them to the other segment would do to their annual fee at 30 October 2026 values.
--
-- Joins start from clients and are all LEFT, so a family with no accounts or no positions keeps one row;
-- COALESCE turns its NULL sum into the 0 it means, which HAVING can then compare.

SELECT c.client_id,
       c.name,
       c.adviser,
       c.segment,
       ROUND(COALESCE(SUM(h.market_value *
                          CASE WHEN a.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END), 0), 2) AS aum_usd,
       -- Rate gaps between the segments: 30, 20 and 25 basis points. A UHNW family moving to HNW pays
       -- more (+), an HNW family moving to UHNW pays less (-).
       ROUND(COALESCE(SUM(h.market_value *
                          CASE WHEN a.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END *
                          CASE a.account_type WHEN 'discretionary' THEN 0.0030
                                              WHEN 'advisory'      THEN 0.0020
                                              WHEN 'trust'         THEN 0.0025 END), 0)
             * CASE c.segment WHEN 'UHNW' THEN 1 ELSE -1 END, 2) AS fee_change_usd
FROM clients AS c
LEFT JOIN accounts AS a ON a.client_id = c.client_id
LEFT JOIN holdings AS h ON h.account_id = a.account_id
LEFT JOIN fx_rates AS fx
       ON fx.currency = a.currency
      AND fx.date = '2026-10-30'
GROUP BY c.client_id, c.name, c.adviser, c.segment
HAVING (c.segment = 'UHNW'
        AND COALESCE(SUM(h.market_value *
                         CASE WHEN a.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END), 0) < 20000000)
    OR (c.segment = 'HNW'
        AND COALESCE(SUM(h.market_value *
                         CASE WHEN a.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END), 0) >= 10000000)
ORDER BY aum_usd DESC, c.client_id;
