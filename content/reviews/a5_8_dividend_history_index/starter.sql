-- Create the index, then end with Tobias's query, unchanged.

SELECT transaction_id, date, ticker, quantity, price, amount
FROM transactions
WHERE account_id = 'ACC0053' AND type = 'DIVIDEND' AND date >= '2026-01-01'
ORDER BY date, transaction_id;
