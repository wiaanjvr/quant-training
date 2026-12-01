-- A FULL OUTER JOIN on the whole key keeps the positions only we report, the positions only the custodian
-- reports, and the ones both report. The one-sided rows have NULL on the missing side, so they are asked
-- for with IS NULL: `h.quantity <> c.quantity` is never true for them. A cash line has no ticker on either
-- side and is left out. A repeated line in the statement produces identical rows, which DISTINCT removes.
SELECT DISTINCT
       COALESCE(h.account_id, c.account_id) AS account_id,
       COALESCE(h.ticker, c.ticker)         AS ticker,
       h.quantity                           AS book_quantity,
       c.quantity                           AS custodian_quantity
FROM holdings AS h
FULL OUTER JOIN custodian_positions AS c
    ON c.account_id = h.account_id AND c.ticker = h.ticker
WHERE COALESCE(h.ticker, c.ticker) IS NOT NULL
  AND (h.account_id IS NULL OR c.account_id IS NULL OR h.quantity <> c.quantity)
ORDER BY account_id, ticker;
