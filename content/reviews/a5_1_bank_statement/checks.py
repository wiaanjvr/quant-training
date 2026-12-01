from qcheck import CheckFailed, check

COLUMNS = ["transaction_id", "date", "type", "amount"]

# Independent of the solution: the missing quantity is replaced by zero before the comparison.
REFERENCE = """
SELECT transaction_id AS transaction_id, date AS date, type AS type, amount AS amount
FROM transactions
WHERE account_id = 'ACC0035' AND date > '2026-06-30' AND COALESCE(quantity, 0) <= 5000
ORDER BY date, transaction_id
"""

# Read off the account's movement list by hand: nine movements since 1 July, two of them trades of more
# than 5,000 shares (T005754 DVR, T005998 YRP).
BY_HAND = [
    ("T005753", "2026-07-20", "SELL", 353358.0),
    ("T005755", "2026-07-20", "BUY", -560889.0),
    ("T005756", "2026-07-20", "BUY", -424315.6),
    ("T005875", "2026-08-25", "WITHDRAWAL", -490000.0),
    ("T005921", "2026-09-09", "WITHDRAWAL", -250000.0),
    ("T005999", "2026-09-30", "BUY", -257943.0),
    ("T006000", "2026-09-30", "FEE", -72603.16),
]
CASH = {"T005875", "T005921", "T006000"}
BLOCK = {"T005754", "T005998"}


def shaped(s):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be a SELECT.")
    if [c.lower() for c in s.result.columns] != COLUMNS:
        raise CheckFailed(f"Your columns are ({', '.join(s.result.columns)}); Dev asked for ({', '.join(COLUMNS)}).")
    return {row[0] for row in s.result.rows}


@check("The cash movements are on the list", concept="sql.null_semantics")
def cash_kept(s):
    missing = sorted(CASH - shaped(s))
    if missing:
        raise CheckFailed(
            f"{missing[0]} is a cash movement and it is missing. Its quantity is NULL, so any comparison with it, "
            "`quantity <= 5000` or `NOT (quantity > 5000)` alike, is NULL, and WHERE drops the row. Decide "
            "explicitly what a missing quantity means."
        )


@check("The block trades are not", concept="sql.null_semantics")
def block_trades_out(s):
    found = sorted(BLOCK & shaped(s))
    if found:
        raise CheckFailed(f"{found[0]} is a trade of more than 5,000 shares; it belongs on the block account's statement.")


@check("Trades of 5,000 shares or fewer are on the list", concept="sql.select")
def small_trades_kept(s):
    missing = sorted({"T005753", "T005755", "T005756", "T005999"} - shaped(s))
    if missing:
        raise CheckFailed(f"{missing[0]} is a trade of 5,000 shares or fewer, so it settles through the bank and belongs here.")


@check("Every other movement since 1 July, in order, matches an independent query", concept="sql.null_semantics")
def reference(s):
    shaped(s)
    s.expect_result(REFERENCE, ordered=True)


@check("The list matches the movements read by hand", concept="sql.null_semantics")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)
