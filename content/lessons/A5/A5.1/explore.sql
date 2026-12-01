-- firm.db: one database, every fact stored once. Run this, then change it.
-- The Result tab shows the rows of the last query in the script.

SELECT transaction_id, date, type, ticker, quantity, price, amount
FROM transactions
WHERE account_id = 'ACC0044'
  AND date BETWEEN '2026-04-01' AND '2026-06-30'
ORDER BY date, transaction_id;
