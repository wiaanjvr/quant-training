-- Dev's filter: every movement on ACC0035 since 1 July 2026 except trades of more than 5,000 shares.
SELECT transaction_id, date, type, amount
FROM transactions
WHERE account_id = 'ACC0035'
  AND date >= '2026-07-01'
  AND NOT (quantity > 5000)
ORDER BY date, transaction_id;
