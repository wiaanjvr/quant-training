-- The broker's trade feed for the last two weeks of October, loaded as it arrived. Three tickers were
-- typed by hand at the broker's end.
CREATE TABLE stg_broker_trades AS
SELECT transaction_id, account_id, date, type, ticker, quantity, price, amount
FROM transactions
WHERE date >= '2026-10-20';

UPDATE stg_broker_trades SET ticker = 'BSA ' WHERE transaction_id = 'T006144';
UPDATE stg_broker_trades SET ticker = 'msg' WHERE transaction_id = 'T006147';
UPDATE stg_broker_trades SET ticker = 'GRB.L' WHERE transaction_id = 'T006155';
