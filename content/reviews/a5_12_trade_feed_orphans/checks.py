from qcheck import check

COLUMNS = ["transaction_id", "ticker"]

# Read off the feed by hand: the three hand-typed tickers.
ORPHANS = [("T006144", "BSA "), ("T006147", "msg"), ("T006155", "GRB.L")]

REFERENCE = """
SELECT t.transaction_id, t.ticker
FROM stg_broker_trades AS t
WHERE t.ticker IS NOT NULL AND NOT EXISTS (SELECT 1 FROM securities AS s WHERE s.ticker = t.ticker)
ORDER BY t.transaction_id
"""

NEW_LISTING = """
INSERT INTO securities (ticker, name, sector, currency, listed, beta)
VALUES (NULL, 'Kestrel Infrastructure (pending)', 'Utilities', 'GBP', '2026-11-02', 0.8);
INSERT INTO stg_broker_trades (transaction_id, account_id, date, type, ticker, quantity, price, amount)
VALUES ('T006167', 'ACC0034', '2026-10-30', 'BUY', 'NBG', 100, 203.0, -20300.0);
"""


@check("The failing rows are the three hand-typed tickers", concept="sql.dbt_tests",
       feedback="Keep the feed rows with a ticker that finds no security. A deposit or withdrawal has no ticker, which "
       "is not a broken relationship: leave NULLs to a not_null test.")
def orphans(s):
    s.expect_result(rows=ORPHANS, columns=COLUMNS, ordered=True)


@check("The same answer as an independent NOT EXISTS query", concept="sql.dbt_tests")
def reference(s):
    s.expect_result(REFERENCE, ordered=True)


@check("Still right when the security master holds a row with no ticker", category="edge", concept="sql.dbt_tests",
       feedback="`ticker NOT IN (SELECT ticker FROM securities)` is never true once that list contains a NULL, so the "
       "test reports nothing. Use an anti-join (`LEFT JOIN ... IS NULL`, or `NOT EXISTS`).")
def null_parent(s):
    s.expect_rerun(NEW_LISTING, REFERENCE, ordered=True)
