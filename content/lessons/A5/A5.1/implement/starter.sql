-- Step 1: which of client C012's accounts is the US dollar one?
SELECT account_id, client_id, account_type, currency
FROM accounts
WHERE client_id = 'C012';

-- Step 2: replace this query with the position sheet the brief specifies.
SELECT ticker, quantity, average_cost, market_value
FROM holdings
LIMIT 5;
