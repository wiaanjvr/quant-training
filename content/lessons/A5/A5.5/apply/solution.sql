-- Tobias's month-end league tables: each company's return since the previous month end,
-- and its place in its sector on every month end.
WITH month_ends AS (
    -- The last day in each calendar month on which the market traded, taken from the data.
    SELECT MAX(date) AS month_end
    FROM prices
    GROUP BY strftime('%Y-%m', date)
),
month_end_closes AS (
    -- Reduce the prices to month-end rows first, so that LAG reaches back one month, not one day.
    SELECT p.date AS month_end, s.sector, p.ticker, p.close,
           p.close / LAG(p.close) OVER (PARTITION BY p.ticker ORDER BY p.date) - 1 AS monthly_return
    FROM prices AS p
    JOIN month_ends AS m ON m.month_end = p.date
    JOIN securities AS s ON s.ticker = p.ticker
)
SELECT month_end, sector, ticker, close, monthly_return,
       RANK() OVER by_return AS sector_rank,
       NTILE(3) OVER (PARTITION BY month_end, sector ORDER BY monthly_return DESC, ticker) AS tercile
FROM month_end_closes
WHERE monthly_return IS NOT NULL      -- the first month end has nothing to measure from
WINDOW by_return AS (PARTITION BY month_end, sector ORDER BY monthly_return DESC)
ORDER BY month_end, sector, sector_rank, ticker;
