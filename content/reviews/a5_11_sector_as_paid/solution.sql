-- Dividends received in 2024, in US dollars, by sector as classified when paid.
-- The fact's security_key already points at the classification that was true on the day.
SELECT s.sector, SUM(f.amount_usd) AS dividends_usd
FROM fact_dividend AS f
JOIN dim_security AS s ON s.security_key = f.security_key
WHERE f.date BETWEEN '2024-01-01' AND '2024-12-31'
GROUP BY s.sector
ORDER BY s.sector;
