-- For each fund, September's NAV per unit as the firm knew it when the statements went out on
-- 5 October, beside the figure it believes now. A fund with no September NAV by then shows NULL.
SELECT
    fund,
    MAX(CASE WHEN known_from <= '2026-10-05' AND (known_to IS NULL OR '2026-10-05' < known_to)
             THEN nav_per_unit END) AS statement_nav,
    MAX(CASE WHEN known_to IS NULL THEN nav_per_unit END) AS current_nav
FROM fund_navs
WHERE month_end = '2026-09-30'
GROUP BY fund
ORDER BY fund;
