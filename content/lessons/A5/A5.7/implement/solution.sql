-- Book trade TRD-0412: ACC0021 buys 9,240 KGN at 216.51 on 2026-10-30.
-- 9,240 x 216.51 = 2,000,552.40 leaves the account; the shares and the log entry arrive with it.

BEGIN;

UPDATE cash_balances
SET balance = balance - 2000552.40
WHERE account_id = 'ACC0021';

UPDATE positions
SET quantity = quantity + 9240
WHERE account_id = 'ACC0021' AND ticker = 'KGN';

INSERT INTO trade_log (trade_id, account_id, ticker, side, quantity, price, amount, trade_date)
VALUES ('TRD-0412', 'ACC0021', 'KGN', 'BUY', 9240, 216.51, -2000552.40, '2026-10-30');

COMMIT;

SELECT c.account_id, c.balance, p.quantity
FROM cash_balances AS c
JOIN positions AS p ON p.account_id = c.account_id AND p.ticker = 'KGN'
WHERE c.account_id = 'ACC0021';
