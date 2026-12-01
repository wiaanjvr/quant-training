-- A calendar from a recursive CTE, then an anti-join against the feed.
WITH RECURSIVE day(d) AS (
    SELECT '2026-10-01'
    UNION ALL
    SELECT date(d, '+1 day') FROM day WHERE d < '2026-10-30'
)
SELECT d AS date
FROM day
WHERE strftime('%w', d) NOT IN ('0', '6')
  AND NOT EXISTS (SELECT 1 FROM vendor_feed AS f WHERE f.date = day.d AND f.ticker = 'HVU')
ORDER BY d;
