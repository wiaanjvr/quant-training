from qcheck import CheckFailed, check

COLUMNS = ["fund", "valuation_date", "nav_per_unit", "received_on"]
# Read off the statements by hand.
BY_HAND = [
    ("Harrowgate Infrastructure II", "2026-03-31", 1.2153, "2026-05-15"),
    ("Kestrel Ventures III", "2025-12-31", 2.1185, "2026-03-13"),
    ("Northmoor Property Debt", "2026-03-31", 1.0105, "2026-05-05"),
    ("Saltmarsh Growth Equity", "2025-12-31", 1.4388, "2026-04-17"),
]
# Written independently of the solution: correlated subqueries for the newest quarter and its last statement.
REFERENCE = """
SELECT n.fund, n.valuation_date, n.nav_per_unit, n.received_on
FROM fund_navs AS n
WHERE n.received_on <= '2026-05-15'
  AND n.valuation_date = (SELECT MAX(v.valuation_date) FROM fund_navs AS v
                          WHERE v.fund = n.fund AND v.received_on <= '2026-05-15')
  AND n.received_on = (SELECT MAX(r.received_on) FROM fund_navs AS r
                       WHERE r.fund = n.fund AND r.valuation_date = n.valuation_date AND r.received_on <= '2026-05-15')
ORDER BY n.fund
"""
LATER_STATEMENTS = """
INSERT INTO fund_navs VALUES ('Saltmarsh Growth Equity', '2026-03-31', '2026-05-14', 1.4655);
INSERT INTO fund_navs VALUES ('Harrowgate Infrastructure II', '2026-03-31', '2026-05-16', 1.2099);
"""


def rows_by_fund(s):
    if s.result is None:
        raise CheckFailed("Your SQL did not return any rows to check. The last statement should be a `SELECT`.")
    names = [c.lower() for c in s.result.columns]
    if names != COLUMNS:
        raise CheckFailed(f"Your columns are ({', '.join(s.result.columns)}); Naledi asks for ({', '.join(COLUMNS)}), in that order.")
    return {row[0]: row for row in s.result.rows}


@check("Each fund as the committee could have seen it on 15 May 2026", concept="sql.point_in_time",
       feedback="Keep only the statements that had arrived by the day, then take each fund's newest quarter end and, "
       "for it, the latest statement among those.")
def by_hand(s):
    rows_by_fund(s)
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)


@check("A statement that arrived on the day itself counts", category="edge", concept="sql.point_in_time",
       feedback="Harrowgate's March NAV arrived on 15 May: `received_on <= '2026-05-15'` includes it. Kestrel's "
       "revision of December arrived on 2 June and could not have been seen.")
def on_the_day(s):
    rows = rows_by_fund(s)
    if rows.get("Harrowgate Infrastructure II", (None, None))[1] != "2026-03-31":
        raise CheckFailed("Harrowgate's March statement arrived on 15 May itself, so the committee could have seen it.")
    if rows.get("Kestrel Ventures III", (None, None, None))[2] != 2.1185:
        raise CheckFailed("Kestrel's December NAV should be the 2.1185 that arrived in March; its revision came in June.")


@check("The newest quarter, not the newest statement", category="edge", concept="sql.point_in_time",
       feedback="Northmoor's revision of December arrived on 11 May, after its March statement. The committee's "
       "newest view of the fund is still March: order by the quarter end first, and by arrival only within it.")
def newest_quarter(s):
    rows = rows_by_fund(s)
    if rows.get("Northmoor Property Debt", (None, None))[1] != "2026-03-31":
        raise CheckFailed("Northmoor should show its March quarter end, not the December revision that arrived later.")


@check("The query works from the dates on statements you have not seen", category="edge", concept="sql.point_in_time",
       feedback="Two more statements arrive in this check, one the day before 15 May and one the day after. A query "
       "that filters on `received_on` and then ranks finds the first and ignores the second.")
def other_statements(s):
    rows_by_fund(s)
    s.expect_rerun(LATER_STATEMENTS, REFERENCE, ordered=True)
