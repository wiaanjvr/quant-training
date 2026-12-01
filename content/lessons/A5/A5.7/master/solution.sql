-- Load the custodian's 10:40 correction into the advisers' book: all at once, and safe to run again.

BEGIN;

-- Rules 2, 3 and 4: the file states each position. Insert what is new, set what has changed, and leave
-- unchanged rows (and every row, on a second run) alone. `restricted` is never named, so it keeps its value.
INSERT INTO positions (account_id, ticker, quantity, updated_at)
SELECT account_id, ticker, quantity, '2026-11-02 10:40'
FROM custodian_snapshot
WHERE quantity > 0
ON CONFLICT (account_id, ticker) DO UPDATE
SET quantity = excluded.quantity,
    updated_at = excluded.updated_at
WHERE positions.quantity <> excluded.quantity;

-- Rules 1 and 2: in the accounts the file covers, and only there, a position the file does not list
-- above zero has been closed.
DELETE FROM positions
WHERE account_id IN (SELECT account_id FROM custodian_snapshot)
  AND NOT EXISTS (
      SELECT 1
      FROM custodian_snapshot AS s
      WHERE s.account_id = positions.account_id
        AND s.ticker = positions.ticker
        AND s.quantity > 0
  );

COMMIT;

-- Rule 7: the summary Dev sends back to the custodian.
SELECT account_id, COUNT(*) AS positions, SUM(quantity) AS shares
FROM positions
WHERE account_id IN (SELECT account_id FROM custodian_snapshot)
GROUP BY account_id
ORDER BY account_id;
