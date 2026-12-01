-- Explore: change the query, run it, read the Result tab. Nothing here is graded.
-- Dev's currency spreadsheet: the holdings book by account currency, each total in its own currency.

SELECT a.currency,
       COUNT(*)            AS positions,
       SUM(h.market_value) AS market_value
FROM holdings AS h
JOIN accounts AS a ON a.account_id = h.account_id
GROUP BY a.currency
ORDER BY a.currency;
