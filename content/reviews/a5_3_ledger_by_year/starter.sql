-- Dividends, fees and net client flows by year and account currency, from the transaction ledger.
SELECT t.date, t.type, t.amount, a.currency
FROM transactions AS t
JOIN accounts AS a ON a.account_id = t.account_id
LIMIT 5;
