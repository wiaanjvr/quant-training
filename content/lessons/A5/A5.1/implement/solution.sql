-- The Okafor Family Trust is client C012. Its accounts:
SELECT account_id, account_type, currency
FROM accounts
WHERE client_id = 'C012';
-- ACC0026 is in euros, ACC0027 in sterling and ACC0053 in US dollars.

-- One row per position in ACC0053, valued against cost. WHERE runs before SELECT, so it filters on the
-- stored key, not on an alias.
SELECT ticker,
       quantity,
       average_cost,
       market_value,
       quantity * average_cost                      AS cost_basis,
       market_value - quantity * average_cost       AS unrealised_gain,
       market_value / (quantity * average_cost) - 1 AS unrealised_return
FROM holdings
WHERE account_id = 'ACC0053'
ORDER BY market_value DESC;
