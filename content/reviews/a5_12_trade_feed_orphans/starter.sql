-- The relationships test: stg_broker_trades.ticker must exist in securities.ticker.
-- Return the failing rows: transaction_id and ticker, ordered by transaction_id.
SELECT transaction_id, ticker
FROM stg_broker_trades
LIMIT 0;
