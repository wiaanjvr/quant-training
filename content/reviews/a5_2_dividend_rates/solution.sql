SELECT t.transaction_id,
       t.ticker,
       t.price              AS paid_per_share,
       f.dividend_per_share AS declared_per_share,
       t.amount
FROM transactions AS t
JOIN fundamentals AS f ON f.ticker = t.ticker AND f.fiscal_year = 2025
WHERE t.account_id = 'ACC0048'
  AND t.type = 'DIVIDEND'
  AND t.date >= '2026-01-01'
ORDER BY t.transaction_id;
