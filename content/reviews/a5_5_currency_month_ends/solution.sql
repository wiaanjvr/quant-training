WITH month_ends AS (
    SELECT currency, MAX(date) AS month_end
    FROM fx_rates
    GROUP BY currency, strftime('%Y-%m', date)
),
moves AS (
    SELECT f.currency, f.date AS month_end, f.usd_per_unit,
           f.usd_per_unit / LAG(f.usd_per_unit) OVER (PARTITION BY f.currency ORDER BY f.date) - 1 AS change
    FROM fx_rates AS f
    JOIN month_ends AS m ON m.currency = f.currency AND m.month_end = f.date
)
SELECT currency, month_end, usd_per_unit, change
FROM moves
WHERE change IS NOT NULL
ORDER BY currency, month_end;
