-- The indexes Dev created after the adviser screen work, reviewed and approved by Tobias.
CREATE INDEX idx_prices_ticker_date ON prices (ticker, date);
CREATE INDEX idx_transactions_account_date ON transactions (account_id, date);
CREATE INDEX idx_transactions_date ON transactions (date);

-- A deposit the custodian booked after the close on 30 September, stamped with the time it arrived.
INSERT INTO transactions (transaction_id, account_id, date, type, ticker, quantity, price, amount, currency)
VALUES ('T006167', 'ACC0021', '2026-09-30 17:05:00', 'DEPOSIT', NULL, NULL, NULL, 1500000.00, 'ZAR');
