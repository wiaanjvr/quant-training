from qcheck import CheckFailed, check

# Independent of the solution: duplicates removed by grouping instead of DISTINCT.
REFERENCE = """
SELECT adviser AS adviser FROM clients
WHERE risk_profile = 'growth' AND segment = 'UHNW'
GROUP BY adviser ORDER BY adviser
"""

# From the client list by hand: C007 and C023 (Camille, Lerato), C020 and C022 (both Priya), C027 (Henrik).
BY_HAND = [("Camille Laurent",), ("Henrik Aasen",), ("Lerato Mabuza",), ("Priya Nair",)]


def advisers(s):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be a SELECT.")
    if [c.lower() for c in s.result.columns] != ["adviser"]:
        raise CheckFailed(
            f"Your columns are ({', '.join(s.result.columns)}); Dev asked for one column, `adviser`. DISTINCT works on "
            "whole result rows, so every extra column can make two rows for the same adviser distinct again."
        )
    return [row[0] for row in s.result.rows]


@check("Each adviser appears once", concept="sql.select")
def once(s):
    names = advisers(s)
    repeated = sorted({n for n in names if names.count(n) > 1})
    if repeated:
        raise CheckFailed(f"{repeated[0]} appears more than once. `SELECT DISTINCT` lists each value once.")


@check("Only advisers of UHNW families with a growth mandate", concept="sql.select")
def filtered(s):
    names = set(advisers(s))
    extra = sorted(names - {row[0] for row in BY_HAND})
    if extra:
        raise CheckFailed(f"{extra[0]} looks after no UHNW family with a growth mandate. Both conditions belong in WHERE.")


@check("In alphabetical order, matching an independent query", concept="sql.select")
def reference(s):
    advisers(s)
    s.expect_result(REFERENCE, ordered=True)


@check("The list matches the one read from the client list by hand", concept="sql.select")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=["adviser"], ordered=True)
