from qcheck import CheckFailed, check

COLUMNS = ["ticker", "name", "currency"]

# Independent of the solution: a LEFT JOIN anti-join with every condition on transactions in ON.
REFERENCE = """
SELECT s.ticker AS ticker, s.name AS name, s.currency AS currency
FROM securities AS s
LEFT JOIN transactions AS t ON t.ticker = s.ticker AND t.type = 'BUY' AND t.date > '2026-06-30'
WHERE t.transaction_id IS NULL
ORDER BY s.ticker
"""

# Read off the trade blotter by hand: the securities whose last purchase by any account is before July.
BY_HAND = [
    ("AMM", "Amberley Mining", "ZAR"),
    ("AVP", "Avalon Petroleum", "ZAR"),
    ("BKL", "Blackwater Logistics", "ZAR"),
    ("CDG", "Cinder Gas", "ZAR"),
    ("JNF", "Juniper Foods", "USD"),
    ("KSC", "Kestrel Capital", "USD"),
    ("LDR", "Lindisfarne Retail", "USD"),
    ("WRW", "Windrush Water", "ZAR"),
]
UNBOUGHT = {row[0] for row in BY_HAND}


def shaped(s):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be a SELECT.")
    if [c.lower() for c in s.result.columns] != COLUMNS:
        raise CheckFailed(f"Your columns are ({', '.join(s.result.columns)}); Dev asked for ({', '.join(COLUMNS)}).")
    return s.result.rows


@check("The list is not empty", concept="sql.anti_joins")
def found(s):
    if not shaped(s):
        raise CheckFailed(
            "Your query found no securities, but some have not been bought since June. After a LEFT JOIN, a security "
            "with no matching purchase has NULL in every `transactions` column, so a condition on `t.type` or `t.date` "
            "in WHERE removes exactly the rows you want: put those conditions in the ON clause, or use NOT EXISTS. "
            "Only a BUY counts as a match, and if you used NOT IN, remember that cash movements put NULL tickers "
            "into the list."
        )


@check("No security bought since 1 July, each security once", concept="sql.anti_joins")
def only_unbought(s):
    tickers = [row[0] for row in shaped(s)]
    if len(tickers) != len(set(tickers)):
        raise CheckFailed("A security appears more than once. An anti-join returns each left-hand row at most once.")
    bought = sorted(set(tickers) - UNBOUGHT)
    if bought:
        raise CheckFailed(f"{bought[0]} was bought on or after 1 July 2026, so it does not belong in the list.")


@check("Every unbought security, in ticker order, matches an independent query", concept="sql.anti_joins")
def reference(s):
    shaped(s)
    s.expect_result(REFERENCE, ordered=True)


@check("The list matches the blotter read by hand", concept="sql.anti_joins")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)
