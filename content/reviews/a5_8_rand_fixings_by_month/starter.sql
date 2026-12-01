-- Rewrite Dev's query so that it searches fx_rates by date. Today it reads:
SELECT substr(date, 1, 7) AS month, AVG(usd_per_unit) AS average_rate, COUNT(*) AS fixings
FROM fx_rates
WHERE currency = 'ZAR' AND strftime('%Y', date) = '2025'
GROUP BY month
ORDER BY month;
