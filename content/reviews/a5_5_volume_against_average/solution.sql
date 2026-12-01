WITH averages AS (
    SELECT ticker, date, volume,
           CASE WHEN COUNT(*) OVER prior_20 = 20 THEN AVG(volume) OVER prior_20 END AS avg_prior_20
    FROM prices
    WHERE ticker IN ('HVU', 'KGN')
    WINDOW prior_20 AS (PARTITION BY ticker ORDER BY date ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING)
)
SELECT ticker, date, volume, avg_prior_20, volume / avg_prior_20 AS volume_ratio
FROM averages
ORDER BY ticker, date;
