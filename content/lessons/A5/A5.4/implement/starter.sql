-- One value per account: holdings plus cash in US dollars, share of the firm, and a recent-trading flag.
-- The query below is only a look at the two tables; replace it with your own.

SELECT account_id, date, type, ticker, amount
FROM transactions
WHERE account_id = 'ACC0001'
ORDER BY date DESC
LIMIT 5;
