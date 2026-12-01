-- Equality columns first, the range column last.
CREATE INDEX idx_transactions_account_type_date ON transactions (account_id, type, date);

SELECT transaction_id, date, ticker, quantity, price, amount
FROM transactions
WHERE account_id = 'ACC0053' AND type = 'DIVIDEND' AND date >= '2026-01-01'
ORDER BY date, transaction_id;
