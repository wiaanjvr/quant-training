-- Client C014 has three accounts; the trust account is ACC0054 (US dollars).
SELECT account_id, account_type, currency
FROM accounts
WHERE client_id = 'C014';

-- Every movement in the second quarter except Tamar Homeware's. A cash movement has no ticker, and
-- `ticker <> 'TMH'` is NULL for it, so the exclusion has to let NULL through explicitly.
SELECT transaction_id,
       date,
       COALESCE(ticker, 'CASH')                               AS security,
       type || COALESCE(' ' || quantity || ' ' || ticker, '') AS description,
       amount
FROM transactions
WHERE account_id = 'ACC0054'
  AND date BETWEEN '2026-04-01' AND '2026-06-30'
  AND (ticker IS NULL OR ticker <> 'TMH')
ORDER BY date, transaction_id;
