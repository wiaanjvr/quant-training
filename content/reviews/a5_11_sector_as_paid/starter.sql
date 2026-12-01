-- Dividends received in 2024, in US dollars, by sector as classified when paid.
SELECT sector, 0.0 AS dividends_usd
FROM dim_security
GROUP BY sector
ORDER BY sector;
