from qcheck import CheckFailed, check, expect

COLUMNS = [
    "adviser", "aum_usd", "in_usd", "in_gbp", "in_eur", "in_zar",
    "discretionary", "advisory", "trust", "discretionary_share",
]
CURRENCY_COLUMNS = ["in_usd", "in_gbp", "in_eur", "in_zar"]
TYPE_COLUMNS = ["discretionary", "advisory", "trust"]

# Written independently of the solution: a rates list with a USD row, FILTER clauses and TOTAL().
REFERENCE = """
WITH rate(currency, usd_per_unit) AS (
    SELECT currency, usd_per_unit FROM fx_rates WHERE date = '2026-10-30'
    UNION ALL SELECT 'USD', 1.0
), book AS (
    SELECT c.adviser, a.currency, a.account_type, h.market_value * r.usd_per_unit AS usd
    FROM holdings h
    JOIN accounts a USING (account_id)
    JOIN clients c USING (client_id)
    JOIN rate r ON r.currency = a.currency
)
SELECT adviser,
       ROUND(TOTAL(usd), 2) AS aum_usd,
       ROUND(TOTAL(usd) FILTER (WHERE currency = 'USD'), 2) AS in_usd,
       ROUND(TOTAL(usd) FILTER (WHERE currency = 'GBP'), 2) AS in_gbp,
       ROUND(TOTAL(usd) FILTER (WHERE currency = 'EUR'), 2) AS in_eur,
       ROUND(TOTAL(usd) FILTER (WHERE currency = 'ZAR'), 2) AS in_zar,
       ROUND(TOTAL(usd) FILTER (WHERE account_type = 'discretionary'), 2) AS discretionary,
       ROUND(TOTAL(usd) FILTER (WHERE account_type = 'advisory'), 2) AS advisory,
       ROUND(TOTAL(usd) FILTER (WHERE account_type = 'trust'), 2) AS trust,
       ROUND(TOTAL(usd) FILTER (WHERE account_type = 'discretionary') / TOTAL(usd), 4) AS discretionary_share
FROM book
GROUP BY adviser
ORDER BY aum_usd DESC
"""

# Computed with pandas (merge, boolean masks per currency and account type, groupby sum, fillna(0.0)),
# independently of any SQL.
BY_HAND = [
    ("Priya Nair", 120085949.78, 107309961.1, 12775988.68, 0.0, 0.0, 52791559.06, 59300467.31, 7993923.41, 0.4396),
    ("Camille Laurent", 101089811.09, 46184048.4, 17365706.44, 37540056.25, 0.0, 33359351.09, 14317125.1, 53413334.91, 0.33),
    ("Sophie Bramwell", 79782052.25, 49551115.85, 8623391.08, 21607545.32, 0.0, 42200249.35, 22479631.4, 15102171.5, 0.5289),
    ("Lerato Mabuza", 76035224.92, 23787792.33, 6846998.1, 0.0, 45400434.5, 18889156.5, 10286198.8, 46859869.63, 0.2484),
    ("Thomas Ellery", 58062743.66, 28747686.06, 14684174.39, 14630883.21, 0.0, 32622460.66, 14110520.04, 11329762.95, 0.5618),
    ("Henrik Aasen", 56614823.2, 21777922.3, 9654943.81, 25181957.08, 0.0, 24164603.81, 13029513.2, 19420706.19, 0.4268),
]
EXPECTED = {row[0]: dict(zip(COLUMNS, row)) for row in BY_HAND}
FIRM_TOTAL = 491_670_604.90


def rows(s, first=False):
    """The player's rows as {adviser: {column: value}}, once the shape is right."""
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the grouped SELECT.")
    names = [c.lower() for c in s.result.columns]
    if names != COLUMNS:
        if not first:
            raise CheckFailed("This check reads the ten columns of the brief; fix the column names first.")
        raise CheckFailed(
            f"Your columns are ({', '.join(s.result.columns)}); the brief asks for ({', '.join(COLUMNS)}), in that "
            "order. Name each computed column with `AS`."
        )
    got = {}
    for row in s.result.rows:
        if row[0] in got:
            raise CheckFailed(f"{row[0]} appears on more than one row. Group by the adviser alone.")
        got[row[0]] = dict(zip(COLUMNS, row))
    return got


def value(row, column):
    v = row[column]
    if v is None:
        raise CheckFailed(
            f"`{column}` for {row['adviser']} is NULL. `SUM` of a `CASE` with no `ELSE` is NULL when no row "
            "matches: write `ELSE 0`, or wrap the sum in `COALESCE(..., 0)`."
        )
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        raise CheckFailed(f"`{column}` for {row['adviser']} should be a number, but it is {v!r}.")
    return v


def compare(s, columns, hint):
    got = rows(s)
    for name, want in EXPECTED.items():
        if name not in got:
            raise CheckFailed(f"There is no row for {name}.")
        for column in columns:
            v = value(got[name], column)
            if abs(v - want[column]) > 0.011:
                raise CheckFailed(f"`{column}` for {name} is {v:,.2f}; it should be {want[column]:,.2f}. {hint}")


@check("One row per adviser, with the ten columns named and ordered as specified", concept="sql.group_by")
def shape(s):
    got = rows(s, first=True)
    if set(got) != set(EXPECTED):
        raise CheckFailed(
            f"Expected one row for each of the six advisers; your advisers are {sorted(map(str, got))}. "
            "Group by `c.adviser` alone: the currencies and account types become columns, not rows."
        )


@check("aum_usd is each adviser's whole book in US dollars", concept="sql.group_by")
def totals(s):
    got = rows(s)
    total = sum(value(row, "aum_usd") for row in got.values())
    if abs(total - 1_222_728_145.15) < 1:
        raise CheckFailed("Your `aum_usd` column adds market values in four currencies as if they were dollars.")
    compare(s, ["aum_usd"], "Convert each holding with its account currency's rate for 2026-10-30, 1.0 for USD.")


@check(
    "A part with nothing in it is 0.0, not NULL",
    category="edge",
    concept="sql.conditional_aggregation",
    feedback="Five of the six advisers have no rand accounts, and Priya Nair has no euro accounts. Their cells "
    "must read 0.0.",
)
def zero_not_null(s):
    got = rows(s)
    for name in ["Priya Nair", "Henrik Aasen"]:
        if name in got:
            for column in ["in_eur", "in_zar"] if name == "Priya Nair" else ["in_zar"]:
                expect.equal(value(got[name], column), 0.0, what=f"{column} for {name}")


@check("The currency columns split each book by the currency of its accounts", concept="sql.conditional_aggregation")
def currency_split(s):
    compare(
        s,
        CURRENCY_COLUMNS,
        "Each currency column adds up the converted value of the holdings whose account is in that currency.",
    )


@check(
    "The four currency columns add back to aum_usd on every row",
    category="numerical",
    concept="sql.conditional_aggregation",
    feedback="Every holding sits in exactly one currency, so the four columns partition the book. If they do "
    "not add up, a holding is in no column (a missing currency or an unconverted USD holding) or in two.",
)
def currency_adds_up(s):
    for name, row in rows(s).items():
        parts = sum(value(row, column) for column in CURRENCY_COLUMNS)
        expect.close(parts, value(row, "aum_usd"), tol=0.03, what=f"in_usd + in_gbp + in_eur + in_zar for {name}")


@check("The account-type columns split each book by the type of its accounts", concept="sql.conditional_aggregation")
def type_split(s):
    compare(
        s,
        TYPE_COLUMNS,
        "Each account-type column adds up the converted value of the holdings in accounts of that type, in every "
        "currency, US dollars included.",
    )


@check(
    "The three account-type columns add back to aum_usd on every row",
    category="numerical",
    concept="sql.conditional_aggregation",
    feedback="Every account has one of the three types, so these columns partition the book too.",
)
def type_adds_up(s):
    for name, row in rows(s).items():
        parts = sum(value(row, column) for column in TYPE_COLUMNS)
        expect.close(parts, value(row, "aum_usd"), tol=0.03, what=f"discretionary + advisory + trust for {name}")


@check("discretionary_share is the discretionary weight of each book, as a decimal", concept="fin.portfolio_weights")
def share(s):
    got = rows(s)
    for name, want in EXPECTED.items():
        if name not in got:
            continue
        v = value(got[name], "discretionary_share")
        if v > 1:
            raise CheckFailed(
                f"`discretionary_share` for {name} is {v}. A weight is a decimal between 0 and 1; did you multiply by 100?"
            )
        if v == 0 and want["discretionary_share"] > 0:
            raise CheckFailed(
                f"`discretionary_share` for {name} is 0. If both sums are integers SQLite divides as integers; make "
                "sure the values you divide are the converted (real) amounts."
            )
        if abs(v - want["discretionary_share"]) > 0.00011:
            raise CheckFailed(
                f"`discretionary_share` for {name} is {v}; it should be {want['discretionary_share']}: discretionary "
                "value divided by the adviser's whole book, rounded to 4 places."
            )


@check("The pack matches the figures computed by hand", concept="sql.conditional_aggregation")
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
