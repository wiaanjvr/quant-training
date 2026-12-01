-- Losses by sector: rows are company-years; HAVING keeps the sectors with at least two loss-making ones.
SELECT s.sector,
       COUNT(*)                                                       AS company_years,
       COUNT(*) FILTER (WHERE f.net_income_m < 0)                      AS loss_years,
       COUNT(DISTINCT CASE WHEN f.net_income_m < 0 THEN f.ticker END)  AS loss_companies
FROM fundamentals AS f
JOIN securities AS s ON s.ticker = f.ticker
GROUP BY s.sector
HAVING COUNT(*) FILTER (WHERE f.net_income_m < 0) >= 2
ORDER BY loss_years DESC, s.sector;
