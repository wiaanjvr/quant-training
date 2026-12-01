-- The partners' pack: one row per adviser, the book split by currency and by account type, in US dollars.
-- This is a starting point only: the adviser totals in their accounts' currencies, unconverted.

SELECT c.adviser, a.currency, a.account_type, SUM(h.market_value) AS market_value
FROM holdings AS h
JOIN accounts AS a ON a.account_id = h.account_id
JOIN clients  AS c ON c.client_id  = a.client_id
GROUP BY c.adviser, a.currency, a.account_type
ORDER BY c.adviser, a.currency, a.account_type;
