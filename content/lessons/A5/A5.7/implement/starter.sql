-- Book trade TRD-0412: ACC0021 buys 9,240 KGN at 216.51 on 2026-10-30.
-- The cash, the position and the trade log must be committed together or not at all.

-- The account and its KGN position as they stand this morning:
SELECT c.account_id, c.balance, p.quantity
FROM cash_balances AS c
JOIN positions AS p ON p.account_id = c.account_id AND p.ticker = 'KGN'
WHERE c.account_id = 'ACC0021';
