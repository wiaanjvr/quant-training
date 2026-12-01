-- Move USD 250,000.00 from ACC0020 to ACC0060 as transfer TRF-0091, dated 2026-11-02.

SELECT account_id, balance FROM cash_balances WHERE account_id IN ('ACC0020', 'ACC0060') ORDER BY account_id;
