import re

from qcheck import CheckFailed, check

COLUMNS = ["account_id", "ticker", "book_quantity", "custodian_quantity"]

# Written independently of the solution: two NOT EXISTS anti-joins and an inner join for the quantity
# differences, combined with UNION (which also removes repeated rows).
REFERENCE = """
SELECT account_id, ticker, book_quantity, custodian_quantity FROM (
    SELECT h.account_id AS account_id, h.ticker AS ticker, h.quantity AS book_quantity, NULL AS custodian_quantity
    FROM holdings AS h
    WHERE NOT EXISTS (SELECT 1 FROM custodian_positions AS c
                      WHERE c.account_id = h.account_id AND c.ticker = h.ticker)
    UNION
    SELECT c.account_id, c.ticker, NULL, c.quantity
    FROM custodian_positions AS c
    WHERE c.ticker IS NOT NULL
      AND NOT EXISTS (SELECT 1 FROM holdings AS h WHERE h.account_id = c.account_id AND h.ticker = c.ticker)
    UNION
    SELECT h.account_id, h.ticker, h.quantity, c.quantity
    FROM holdings AS h
    JOIN custodian_positions AS c ON c.account_id = h.account_id AND c.ticker = h.ticker
    WHERE c.quantity <> h.quantity
)
ORDER BY account_id, ticker
"""

# Worked out by hand from the statement: ACC0034's six trades of 30 October (not yet settled at the
# custodian), one quantity difference and one missing line not explained by any trade, and one position
# the custodian reports in an account that never traded it.
BY_HAND = [
    ("ACC0012", "HXR", None, 1500),
    ("ACC0034", "BSA", 5180, 6480),
    ("ACC0034", "EMW", None, 3980),
    ("ACC0034", "FEL", 4270, 4070),
    ("ACC0034", "LDR", 1950, 2630),
    ("ACC0034", "NGB", 601, 474),
    ("ACC0034", "TMH", 7833, None),
    ("ACC0041", "OKG", 33000, 30300),
    ("ACC0060", "PNF", 185000, None),
]

# Statements the player has not seen, applied inside a savepoint and rolled back afterwards.
ONE_SIDED = [
    "DELETE FROM custodian_positions WHERE account_id = 'ACC0001' AND ticker = 'ASE'",
    "INSERT INTO custodian_positions (account_id, ticker, quantity) VALUES ('ACC0001', 'RVD', 2500)",
    "INSERT INTO custodian_positions (account_id, ticker, quantity) VALUES ('ACC0001', NULL, 12345.67)",
    "UPDATE custodian_positions SET quantity = 18000 WHERE account_id = 'ACC0001' AND ticker = 'CRA'",
]
REPEATED = [
    "INSERT INTO custodian_positions (account_id, ticker, quantity) VALUES ('ACC0041', 'OKG', 30300)",
    "INSERT INTO custodian_positions (account_id, ticker, quantity) VALUES ('ACC0001', 'ASE', 109200)",
    "INSERT INTO custodian_positions (account_id, ticker, quantity) VALUES ('ACC0001', 'ASE', 109200)",
    "INSERT INTO custodian_positions (account_id, ticker, quantity) VALUES ('ACC0012', 'HXR', 1500)",
]


def shaped(s):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the SELECT that lists the breaks.")
    if [c.lower() for c in s.result.columns] != COLUMNS:
        raise CheckFailed(
            f"Your columns are ({', '.join(s.result.columns)}); Eleanor asks for ({', '.join(COLUMNS)}), in that order."
        )
    return s.result.rows


def keys(s):
    return {(row[0], row[1]) for row in shaped(s)}


def well_shaped(s):
    """For hidden checks: True when the result has the specified columns (a visible check reports otherwise)."""
    return s.result is not None and [c.lower() for c in s.result.columns] == COLUMNS


def last_select(s):
    for statement in reversed(s.statements):
        bare = re.sub(r"--[^\n]*|/\*.*?\*/", " ", statement, flags=re.S).strip()
        if bare.lower().startswith(("select", "with")):
            return bare.rstrip().rstrip(";")
    raise CheckFailed("I could not find a final SELECT statement to re-run.")


def on_another_statement(s, changes):
    """The player's query and the reference, both run on a changed statement that is then restored."""
    query = last_select(s)
    s.db.execute("SAVEPOINT another_statement")
    try:
        for change in changes:
            s.db.execute(change)
        mine = [tuple(row) for row in s.db.execute(query).fetchall()]
        want = [tuple(row) for row in s.db.execute(REFERENCE).fetchall()]
    finally:
        s.db.execute("ROLLBACK TO another_statement")
        s.db.execute("RELEASE another_statement")
    return mine, want


@check("The columns are the four Eleanor asked for", concept="sql.select")
def columns(s):
    shaped(s)


@check("No cash line is listed as a break", concept="sql.null_semantics")
def no_cash(s):
    cash = [row for row in shaped(s) if row[1] is None]
    if cash:
        raise CheckFailed(
            f"{len(cash)} of your rows have no ticker, for example account {cash[0][0]}: those are the custodian's cash "
            "lines. A NULL ticker cannot equal anything, so a cash line never matches a position and looks like a "
            "break on the custodian's side. Leave out the rows with no ticker on either side."
        )


@check("Quantity differences are listed", concept="sql.inner_outer_joins")
def mismatches(s):
    missing = sorted({("ACC0034", "BSA"), ("ACC0034", "FEL"), ("ACC0041", "OKG")} - keys(s))
    if missing:
        raise CheckFailed(f"{missing[0][1]} in {missing[0][0]} is in both records with different quantities, and it is not in your list.")


@check("Positions only the book reports are listed", concept="sql.anti_joins")
def book_only(s):
    missing = sorted({("ACC0034", "TMH"), ("ACC0060", "PNF")} - keys(s))
    if missing:
        raise CheckFailed(
            f"{missing[0][1]} in {missing[0][0]} is in `holdings` but not in the custodian's statement, and it is not in "
            "your list. The row with no partner on the custodian's side has to survive the join and then be asked "
            "for: every comparison with the missing side is NULL, never TRUE, so ask with IS NULL."
        )


@check("Positions only the custodian reports are listed", concept="sql.anti_joins")
def custodian_only(s):
    missing = sorted({("ACC0012", "HXR"), ("ACC0034", "EMW")} - keys(s))
    if missing:
        raise CheckFailed(
            f"{missing[0][1]} in {missing[0][0]} is on the custodian's statement but not in `holdings`, and it is not in "
            "your list. A join that keeps only the rows of `holdings` cannot find a row `holdings` does not have, "
            "and a comparison with the missing book quantity is never TRUE."
        )


@check("The list matches an independent query, in account and ticker order", concept="sql.anti_joins")
def reference(s):
    shaped(s)
    s.expect_result(REFERENCE, ordered=True)


@check("The list matches the breaks worked out by hand", concept="se.assertions")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.join_cardinality",
    feedback="A position appears more than once in your list. A line repeated in the custodian's file joins "
    "to the same position again, so every repeated line repeats the rows it matches. One break is one row.",
)
def each_break_once(s):
    if not well_shaped(s):
        return
    rows = shaped(s)
    found = [(row[0], row[1]) for row in rows]
    if len(found) != len(set(found)):
        raise CheckFailed("A break was listed twice.")


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="sql.anti_joins",
    feedback="On another statement your list was wrong. Breaks of every kind can appear in any account, "
    "including accounts that had none this month, and a statement may carry more than one cash line for an "
    "account. The query must find them from the two tables alone.",
)
def other_statement(s):
    if not well_shaped(s):
        return
    mine, want = on_another_statement(s, ONE_SIDED)
    if mine != want:
        raise CheckFailed("Wrong breaks on another statement.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.join_cardinality",
    feedback="On a statement that repeats lines more often, your list was wrong. A repeated line can belong to "
    "a position that agrees, to one that differs, or to one only the custodian reports, and it may be repeated "
    "more than once. None of those is an extra break.",
)
def repeated_lines(s):
    if not well_shaped(s):
        return
    mine, want = on_another_statement(s, REPEATED)
    if mine != want:
        raise CheckFailed("Wrong breaks on a statement with repeated lines.")
