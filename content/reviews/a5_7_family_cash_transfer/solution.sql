BEGIN;

UPDATE cash_balances SET balance = balance - 250000.00 WHERE account_id = 'ACC0020';
UPDATE cash_balances SET balance = balance + 250000.00 WHERE account_id = 'ACC0060';

INSERT INTO cash_transfers (transfer_id, from_account, to_account, amount, transfer_date)
VALUES ('TRF-0091', 'ACC0020', 'ACC0060', 250000.00, '2026-11-02');

COMMIT;

SELECT account_id, balance FROM cash_balances WHERE account_id IN ('ACC0020', 'ACC0060') ORDER BY account_id;
