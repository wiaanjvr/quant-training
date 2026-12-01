from qcheck import CheckFailed, check, expect

COLUMNS = ["level", "name", "approval_limit_usd"]

# Read off the approvers table in setup.sql by hand: Dev escalates to Naledi, whose limit is exactly the
# trade's size and so covers it.
BY_HAND = [(0, "Dev Raman", 250000.0), (1, "Naledi Dube", 5000000.0)]

# Written independently of the solution: climb the whole chain, then keep the rows up to and including the
# first sufficient limit.
REFERENCE = """
WITH RECURSIVE up(level, person_id, next_id, lim) AS (
    SELECT 0, person_id, escalates_to, approval_limit_usd FROM approvers WHERE person_id = 'DR'
    UNION ALL
    SELECT up.level + 1, a.person_id, a.escalates_to, a.approval_limit_usd
    FROM up JOIN approvers a ON a.person_id = up.next_id
)
SELECT up.level, ap.name, up.lim AS approval_limit_usd
FROM up JOIN approvers ap ON ap.person_id = up.person_id
WHERE up.level <= (SELECT MIN(level) FROM up WHERE lim >= 5000000)
ORDER BY up.level
"""


def rows(s):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the SELECT.")
    if [c.lower() for c in s.result.columns] != COLUMNS:
        raise CheckFailed(f"Your columns are ({', '.join(s.result.columns)}); the brief asks for ({', '.join(COLUMNS)}).")
    return list(s.result.rows)


@check(
    "The chain starts with Dev and follows escalates_to upwards",
    concept="sql.recursive_ctes",
    feedback="Anchor the recursion on Dev's row (person_id 'DR') and, in the step, join the approver whose "
    "person_id is the previous row's escalates_to.",
)
def climbs(s):
    got = rows(s)
    if not got or got[0][1] != "Dev Raman":
        raise CheckFailed("The first row of the chain should be Dev Raman at level 0.")
    if len(got) < 2 or got[1][1] != "Naledi Dube":
        raise CheckFailed("Dev escalates to Naledi Dube, so she should be at level 1.")


@check(
    "The climb stops at the first limit that covers the trade, and includes that person",
    category="edge",
    concept="sql.recursive_ctes",
    feedback="A limit covers the trade when it is at least USD 5,000,000. Put the stop in the recursive step, as a "
    "condition on the row being left behind, so that the approver is included and nobody above is reached.",
)
def stops(s):
    names = [r[1] for r in rows(s)]
    if "Ingrid Solberg" in names or "Eleanor Vale" in names:
        raise CheckFailed(
            f"Your chain is {names}. Naledi Dube's limit is exactly USD 5,000,000, which covers the trade, so the "
            "climb ends with her."
        )


@check("Three columns, sorted by level", concept="sql.recursive_ctes")
def whole(s):
    rows(s)
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)
    s.expect_result(REFERENCE, ordered=True)
