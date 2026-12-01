-- The adviser page: one row per adviser with families, accounts, positions and aum_usd.
-- Run shows the rows of your last query. Look at the tables you need first, then replace this query.

SELECT h.account_id, a.client_id, a.currency, h.ticker, h.market_value
FROM holdings AS h
JOIN accounts AS a ON a.account_id = h.account_id
LIMIT 5;
