-- What the committee could have known on 15 May 2026: for each fund, the newest quarter end for which a
-- statement had arrived by then, at the latest revision of it that had arrived by then.
WITH known AS (
    SELECT *
    FROM fund_navs
    WHERE received_on <= '2026-05-15'
),
ranked AS (
    SELECT fund, valuation_date, nav_per_unit, received_on,
           ROW_NUMBER() OVER (PARTITION BY fund ORDER BY valuation_date DESC, received_on DESC) AS newest
    FROM known
)
SELECT fund, valuation_date, nav_per_unit, received_on
FROM ranked
WHERE newest = 1
ORDER BY fund;
