-- The year as a half-open range on the stored text: the primary key (date, currency) can search it.
SELECT substr(date, 1, 7) AS month, AVG(usd_per_unit) AS average_rate, COUNT(*) AS fixings
FROM fx_rates
WHERE currency = 'ZAR' AND date >= '2025-01-01' AND date < '2026-01-01'
GROUP BY month
ORDER BY month;
