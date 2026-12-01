-- Naledi's drawdown table: each company's deepest fall from a previous closing high.
WITH running AS (
    -- Each day's close beside the highest close so far, and the day's position in the company's history.
    SELECT p.ticker, s.sector, p.date, p.close,
           ROW_NUMBER() OVER by_day AS day_no,
           MAX(p.close) OVER (by_day ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_peak
    FROM prices AS p
    JOIN securities AS s ON s.ticker = p.ticker
    WINDOW by_day AS (PARTITION BY p.ticker ORDER BY p.date)
),
drawdowns AS (
    SELECT running.*,
           close / running_peak - 1 AS drawdown,
           -- The last day so far on which the company closed at its high: where the current fall began.
           MAX(CASE WHEN close = running_peak THEN day_no END)
               OVER (PARTITION BY ticker ORDER BY date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS peak_day_no
    FROM running
),
troughs AS (
    -- The deepest day first; if that depth is reached twice, the earlier day first.
    SELECT drawdowns.*,
           ROW_NUMBER() OVER (PARTITION BY ticker ORDER BY drawdown, date) AS depth_order
    FROM drawdowns
),
worst AS (
    SELECT t.sector, t.ticker,
           peak.date            AS peak_date,
           t.running_peak       AS peak_close,
           t.date               AS trough_date,
           t.close              AS trough_close,
           t.drawdown           AS max_drawdown,
           t.day_no - t.peak_day_no AS days_to_trough,
           (SELECT MIN(later.date)
              FROM prices AS later
             WHERE later.ticker = t.ticker
               AND later.date > t.date
               AND later.close >= t.running_peak) AS recovery_date
    FROM troughs AS t
    JOIN drawdowns AS peak ON peak.ticker = t.ticker AND peak.day_no = t.peak_day_no
    WHERE t.depth_order = 1
)
SELECT sector, ticker, peak_date, peak_close, trough_date, trough_close, max_drawdown, days_to_trough,
       recovery_date,
       RANK() OVER (PARTITION BY sector ORDER BY max_drawdown) AS sector_rank
FROM worst
ORDER BY sector, sector_rank, ticker;
