-- The restrictions in force on 30 October 2026: added on or before the day, and not lifted by it. An open
-- restriction has a NULL `lifted`, so it has to be let through explicitly. Entries with no ticker restrict
-- no security, and they must be removed from the list: one NULL inside NOT IN makes it never TRUE.
SELECT ticker, name, sector, currency
FROM securities
WHERE ticker NOT IN (
    SELECT ticker
    FROM restricted_list
    WHERE ticker IS NOT NULL
      AND added <= '2026-10-30'
      AND (lifted IS NULL OR lifted > '2026-10-30')
)
ORDER BY currency, ticker;
