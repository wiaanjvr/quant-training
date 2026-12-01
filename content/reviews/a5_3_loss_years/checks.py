from qcheck import CheckFailed, check, expect

COLUMNS = ["sector", "company_years", "loss_years", "loss_companies"]

# Written independently of the solution: SUM over booleans, a grouped subquery and WHERE.
REFERENCE = """
SELECT sector, company_years, loss_years, loss_companies
FROM (SELECT s.sector,
             COUNT(*) AS company_years,
             SUM(f.net_income_m < 0) AS loss_years,
             COUNT(DISTINCT CASE WHEN f.net_income_m < 0 THEN s.ticker END) AS loss_companies
      FROM securities s, fundamentals f
      WHERE f.ticker = s.ticker
      GROUP BY s.sector)
WHERE loss_years >= 2
ORDER BY loss_years DESC, sector
"""

# Counted with pandas from fundamentals.csv and securities.csv.
BY_HAND = [
    ("Healthcare", 30, 6, 2),
    ("Technology", 30, 5, 1),
    ("Consumer Discretionary", 30, 2, 1),
    ("Energy", 30, 2, 1),
    ("Materials", 30, 2, 1),
]


def rows(s):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the grouped SELECT.")
    if [c.lower() for c in s.result.columns] != COLUMNS:
        raise CheckFailed(f"Your columns are ({', '.join(s.result.columns)}); the brief asks for ({', '.join(COLUMNS)}).")
    return {r[0]: r for r in s.result.rows}


@check(
    "Only the sectors with two or more loss-making company-years",
    concept="sql.having",
    feedback="The threshold is about a sector's count, so it is tested after grouping, in HAVING. A condition on "
    "net_income_m in WHERE removes the profitable rows before anything is counted.",
)
def sectors(s):
    got = rows(s)
    want = {row[0] for row in BY_HAND}
    if set(got) != want:
        raise CheckFailed(f"Your sectors are {sorted(map(str, got))}; they should be {sorted(want)}.")


@check(
    "company_years, loss_years and loss_companies each count what they say",
    concept="sql.conditional_aggregation",
    feedback="company_years counts every row of the sector; loss_years only the loss-making rows; loss_companies "
    "the different tickers among those rows, which needs DISTINCT.",
)
def counts(s):
    got = rows(s)
    for sector, years, losses, companies in BY_HAND:
        if sector in got:
            expect.equal(tuple(got[sector][1:]), (years, losses, companies), what=f"the three counts for {sector}")


@check("Sorted by loss_years, largest first, then by sector", concept="sql.having")
def order(s):
    rows(s)
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)
    s.expect_result(REFERENCE, ordered=True)
