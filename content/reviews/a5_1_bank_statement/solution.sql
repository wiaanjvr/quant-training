SELECT transaction_id, date, type, amount
FROM transactions
WHERE account_id = 'ACC0035'
  AND date >= '2026-07-01'
  AND (quantity IS NULL OR quantity <= 5000)
ORDER BY date, transaction_id;
