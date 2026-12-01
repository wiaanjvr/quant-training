-- On Friday the Pillay Family Trust (ACC0057) bought 10,000 Windrush Water (WRW) at R102.11:
-- R1,021,100.00 leaves its cash. This is how the old loader booked a trade: three statements in a row.
-- Every run starts from a fresh copy of the database. Nothing here is graded.

UPDATE cash_balances SET balance = balance - 1021100.00 WHERE account_id = 'ACC0057';
UPDATE positions SET quantity = quantity + 10000 WHERE account_id = 'ACC0057' AND ticker = 'WRW';
INSERT INTO trade_log (trade_id, account_id, ticker, side, quantity, price, amount, trade_date)
VALUES ('TRD-0415', 'ACC0057', 'WRW', 'BUY', 10000, 102.11, -1021100.00, '2026-10-30');

-- Before the trade: balance 7,365,260.07 and 122,800 WRW shares.
SELECT c.account_id, c.balance, p.quantity AS wrw_shares
FROM cash_balances AS c
JOIN positions AS p ON p.account_id = c.account_id AND p.ticker = 'WRW'
WHERE c.account_id = 'ACC0057';
