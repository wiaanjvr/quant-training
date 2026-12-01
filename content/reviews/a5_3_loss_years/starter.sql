-- Sectors with two or more loss-making company-years, FY2021 to FY2025.
SELECT f.ticker, f.fiscal_year, f.net_income_m, s.sector
FROM fundamentals AS f
JOIN securities AS s ON s.ticker = f.ticker
LIMIT 5;
