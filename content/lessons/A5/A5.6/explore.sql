-- Explore: keys, constraints and point-in-time records. Nothing here is graded.

-- 1. The old sheet repeats Kimber's sector on every row. Today the three copies agree.
SELECT ticker, COUNT(*) AS rows_in_sheet, COUNT(DISTINCT sector) AS sectors
FROM coverage_sheet
GROUP BY ticker;

-- 2. Fiscal 2024 net income as the firm knew it on a given day. Only the last query's rows are shown.
SELECT ticker, fiscal_year, basis, known_from, net_income_m
FROM fundamentals_history
WHERE fiscal_year = 2024
  AND known_from <= '2026-10-30'
  AND (known_to IS NULL OR '2026-10-30' < known_to)
ORDER BY ticker;
