from qcheck import CheckFailed, check, expect

# Read off the deletions in setup.sql: the three weekdays whose HVU row was removed.
BY_HAND = [("2026-10-07",), ("2026-10-19",), ("2026-10-20",)]

# Written independently of the solution: the calendar from a counter, and LEFT JOIN ... IS NULL.
REFERENCE = """
WITH RECURSIVE n(k) AS (SELECT 0 UNION ALL SELECT k + 1 FROM n WHERE k < 29)
SELECT date('2026-10-01', '+' || k || ' days') AS date
FROM n
LEFT JOIN vendor_feed f ON f.date = date('2026-10-01', '+' || k || ' days') AND f.ticker = 'HVU'
WHERE f.ticker IS NULL AND CAST(strftime('%w', '2026-10-01', '+' || k || ' days') AS INTEGER) BETWEEN 1 AND 5
ORDER BY 1
"""


def dates(s):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the SELECT.")
    if [c.lower() for c in s.result.columns] != ["date"]:
        raise CheckFailed(f"Your columns are ({', '.join(s.result.columns)}); the brief asks for one column, `date`.")
    return [r[0] for r in s.result.rows]


@check(
    "No weekends, and no days the feed actually has",
    concept="sql.recursive_ctes",
    feedback="Keep only Monday to Friday: `strftime('%w', d)` is '0' on Sunday and '6' on Saturday.",
)
def weekdays_only(s):
    got = dates(s)
    weekend = [d for d in got if d in {"2026-10-03", "2026-10-04", "2026-10-10", "2026-10-11", "2026-10-17",
                                       "2026-10-18", "2026-10-24", "2026-10-25"}]
    if weekend:
        raise CheckFailed(f"Your list includes {weekend[0]}, a weekend day.")


@check(
    "Every missing HVU day is found, even where the feed has an AMM close",
    concept="sql.subqueries",
    feedback="The feed carries two shares. The anti-join must ask for a row with that date and ticker 'HVU'; a row "
    "for Amberley Mining on the same day does not fill Highveld's gap. And on one day neither share has a close, so "
    "the list of days cannot come from the feed itself: generate the calendar.",
)
def all_found(s):
    got = dates(s)
    missing = [d for (d,) in BY_HAND if d not in got]
    if missing:
        raise CheckFailed(f"Your list does not include {', '.join(missing)}, on which the feed has no HVU close.")


@check("The whole list, sorted", concept="sql.recursive_ctes")
def whole(s):
    dates(s)
    s.expect_result(rows=BY_HAND, columns=["date"], ordered=True)
    s.expect_result(REFERENCE, ordered=True)
