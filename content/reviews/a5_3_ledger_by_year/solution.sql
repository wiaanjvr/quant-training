-- One pass over the ledger: each column sums only the transaction types it is about.
SELECT strftime('%Y', t.date) AS year,
       a.currency,
       ROUND(SUM(CASE WHEN t.type = 'DIVIDEND' THEN t.amount ELSE 0 END), 2)                   AS dividends,
       ROUND(-SUM(CASE WHEN t.type = 'FEE' THEN t.amount ELSE 0 END), 2)                       AS fees,
       ROUND(SUM(CASE WHEN t.type IN ('DEPOSIT', 'WITHDRAWAL') THEN t.amount ELSE 0 END), 2)  AS net_flows
FROM transactions AS t
JOIN accounts AS a ON a.account_id = t.account_id
GROUP BY strftime('%Y', t.date), a.currency
ORDER BY year, a.currency;
