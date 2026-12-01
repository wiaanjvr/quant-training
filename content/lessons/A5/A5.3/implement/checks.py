from qcheck import CheckFailed, check, expect

COLUMNS = ["adviser", "families", "accounts", "positions", "aum_usd"]

# Written independently of the solution: the rates are a list with a USD row added, joined by WHERE.
REFERENCE = """
WITH rate(currency, usd_per_unit) AS (
    SELECT currency, usd_per_unit FROM fx_rates WHERE date = '2026-10-30'
    UNION ALL
    SELECT 'USD', 1.0
), valued AS (
    SELECT c.adviser, c.client_id, a.account_id, h.market_value * r.usd_per_unit AS usd
    FROM holdings h, accounts a, clients c, rate r
    WHERE a.account_id = h.account_id AND c.client_id = a.client_id AND r.currency = a.currency
)
SELECT adviser,
       COUNT(DISTINCT client_id)  AS families,
       COUNT(DISTINCT account_id) AS accounts,
       COUNT(*)                   AS positions,
       ROUND(SUM(usd), 2)         AS aum_usd
FROM valued
GROUP BY adviser
ORDER BY aum_usd DESC
"""

# Computed with pandas from the five tables (merge with validate="many_to_one", groupby, nunique),
# independently of any SQL.
BY_HAND = [
    ("Priya Nair", 6, 12, 110, 120085949.78),
    ("Camille Laurent", 5, 11, 90, 101089811.09),
    ("Sophie Bramwell", 9, 14, 116, 79782052.25),
    ("Lerato Mabuza", 7, 13, 117, 76035224.92),
    ("Thomas Ellery", 9, 14, 118, 58062743.66),
    ("Henrik Aasen", 5, 8, 56, 56614823.2),
]
EXPECTED = {row[0]: row for row in BY_HAND}
FIRM_TOTAL = 491_670_604.90
RAW_TOTAL = 1_222_728_145.15
WITHOUT_USD = 214_312_078.86

JOINS_FIRST = (
    "Your positions add up to {total}, but the holdings book has 607 rows, so a join has dropped or repeated "
    "holdings and no count can be right yet. Fix the joins first (see the positions check)."
)


def rows_by_adviser(s, first=False):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the grouped SELECT.")
    names = [c.lower() for c in s.result.columns]
    if names != COLUMNS:
        if not first:
            raise CheckFailed("This check reads the five columns of the brief; fix the column names first.")
        raise CheckFailed(
            f"Your columns are ({', '.join(s.result.columns)}); the brief asks for ({', '.join(COLUMNS)}), in that "
            "order. Name each computed column with `AS`."
        )
    got = {}
    for row in s.result.rows:
        if row[0] in got:
            raise CheckFailed(
                f"{row[0]} appears on more than one row. One output row should be one adviser: group by the "
                "adviser alone."
            )
        got[row[0]] = row
    return got


def number(value, what):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise CheckFailed(f"{what} should be a number, but it is {value!r}.")
    return value


def column_total(s, index):
    return sum(number(row[index], COLUMNS[index]) for row in s.result.rows)


def positions_total(s):
    return column_total(s, 3)


@check("One row per adviser, with the five columns named and ordered as specified", concept="sql.group_by")
def shape(s):
    got = rows_by_adviser(s, first=True)
    missing = sorted(set(EXPECTED) - set(got))
    extra = sorted(str(name) for name in set(got) - set(EXPECTED))
    if missing or extra:
        raise CheckFailed(
            f"Expected one row for each of the six advisers in `clients`. Missing: {', '.join(missing) or 'none'}; "
            f"unexpected: {', '.join(extra) or 'none'}. One output row is one adviser, so group by `c.adviser`."
        )


@check("positions counts the 607 rows of the holdings book", concept="sql.join_cardinality")
def positions(s):
    got = rows_by_adviser(s)
    total = positions_total(s)
    if total > 607:
        raise CheckFailed(
            f"Your positions add up to {total}; the holdings book has 607 rows. A join is matching some holdings "
            "more than once: the rates join, for example, matches every date unless the date is part of its `ON`."
        )
    if total < 607:
        raise CheckFailed(
            f"Your positions add up to {total}; the holdings book has 607 rows. A join has dropped holdings. "
            "`fx_rates` has no USD rows, so an inner join, or a condition on `fx` in WHERE, loses every US-dollar "
            "holding."
        )
    for name, want in EXPECTED.items():
        if name in got:
            expect.equal(got[name][3], want[3], what=f"positions for {name}")


@check("families counts each family once", concept="sql.group_by")
def families_once(s):
    got = rows_by_adviser(s)
    if positions_total(s) != 607:
        raise CheckFailed(JOINS_FIRST.format(total=positions_total(s)))
    for name, want in EXPECTED.items():
        if name in got and got[name][1] != want[1]:
            raise CheckFailed(
                f"`families` for {name} is {got[name][1]!r}; it should be {want[1]}. A row of your joined table is a "
                "holding, so `COUNT(*)` or `COUNT(c.client_id)` counts holdings. Count distinct client ids."
            )


@check("accounts counts each account once", concept="sql.group_by")
def accounts_once(s):
    got = rows_by_adviser(s)
    if positions_total(s) != 607:
        raise CheckFailed(JOINS_FIRST.format(total=positions_total(s)))
    for name, want in EXPECTED.items():
        if name in got and got[name][2] != want[2]:
            raise CheckFailed(
                f"`accounts` for {name} is {got[name][2]!r}; it should be {want[2]}. Each account appears once per "
                "position it holds, so count distinct account ids."
            )


@check(
    "US-dollar holdings are valued, not lost",
    category="edge",
    concept="sql.inner_outer_joins",
    feedback="`fx_rates` has no USD rows. Keep the LEFT JOIN, put the date inside `ON`, and use 1.0 for US dollars.",
)
def usd_kept(s):
    got = rows_by_adviser(s)
    if any(row[4] is None for row in s.result.rows):
        raise CheckFailed("Some `aum_usd` values are NULL: a holding with no rate contributes NULL to the sum.")
    total = column_total(s, 4)
    if abs(total - WITHOUT_USD) < 1.0:
        raise CheckFailed(f"Your `aum_usd` adds up to {total:,.2f}, the firm without its 324 US-dollar holdings.")
    priya = got.get("Priya Nair")
    if priya is not None and number(priya[4], "aum_usd") < 100_000_000:
        raise CheckFailed(
            f"Priya Nair's `aum_usd` is {priya[4]:,.2f}; her US-dollar accounts alone hold about 107 million."
        )


@check(
    "Every holding is converted at the 30 October rate before it is added",
    category="numerical",
    concept="sql.group_by",
)
def converted(s):
    got = rows_by_adviser(s)
    total = column_total(s, 4)
    if abs(total - RAW_TOTAL) < 1.0:
        raise CheckFailed(
            f"Your `aum_usd` adds up to {total:,.2f}: market values in rand, euros and pounds added as if they were "
            "dollars. Multiply each `market_value` by its currency's `usd_per_unit` for 2026-10-30 before summing."
        )
    if positions_total(s) != 607:
        raise CheckFailed(JOINS_FIRST.format(total=positions_total(s)))
    for name, want in EXPECTED.items():
        if name in got:
            value = number(got[name][4], "aum_usd")
            if abs(value - want[4]) > 0.011:
                raise CheckFailed(
                    f"`aum_usd` for {name} is {value:,.2f}; it should be {want[4]:,.2f}. Check that each holding is "
                    "multiplied by its own account currency's rate for 2026-10-30, with 1.0 for USD."
                )


@check(
    "The six books add up to the firm total, 491,670,604.90",
    concept="sql.group_by",
    feedback="Every holding belongs to one family and every family to one adviser, so the advisers' totals must "
    "add up to the firm's. A shortfall means a holding was dropped; an excess means one was counted twice or a "
    "currency was not converted.",
)
def firm_total(s):
    rows_by_adviser(s)
    expect.close(column_total(s, 4), FIRM_TOTAL, tol=0.05, what="the sum of your aum_usd column")


@check("aum_usd is rounded to cents after summing", category="numerical", concept="sql.group_by")
def rounded(s):
    got = rows_by_adviser(s)
    for name, row in got.items():
        value = number(row[4], "aum_usd")
        if round(value, 2) != value:
            raise CheckFailed(
                f"`aum_usd` for {name} is {value!r}, which is not rounded to cents. Round the sum, not each holding: "
                "`ROUND(SUM(...), 2)`."
            )


@check("The page matches the figures computed by hand", concept="sql.group_by")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=False)


@check("Sorted by aum_usd, largest first", concept="sql.group_by")
def sorted_rows(s):
    try:
        s.expect_result(REFERENCE, ordered=False)
    except CheckFailed:
        raise CheckFailed("The order is checked once the rows themselves are right; see the checks above.") from None
    try:
        s.expect_result(REFERENCE, ordered=True)
    except CheckFailed as exc:
        raise CheckFailed(f"{exc} Sort with `ORDER BY aum_usd DESC`.") from None
