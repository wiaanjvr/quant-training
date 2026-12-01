from qcheck import check, expect

COLUMNS = ["fund", "statement_nav", "current_nav"]
# Read off the table by hand: the version whose period contains 2026-10-05, and the open version.
ROWS = [
    ("Blackthorn Private Credit II", 1.0412, 1.0398),
    ("Larchmere Infrastructure Partners", 1.2870, 1.2870),
    ("Saltmarsh Real Estate Fund", None, 0.9650),
    ("Tidemoor Growth Equity I", 1.5340, 1.5340),
]
REFERENCE = """
SELECT fund,
       MAX(CASE WHEN known_from <= '2026-10-05' AND (known_to IS NULL OR '2026-10-05' < known_to)
                THEN nav_per_unit END) AS statement_nav,
       (SELECT n.nav_per_unit FROM fund_navs AS n
         WHERE n.fund = f.fund AND n.month_end = '2026-09-30' AND n.known_to IS NULL) AS current_nav
FROM fund_navs AS f
WHERE month_end = '2026-09-30'
GROUP BY fund
ORDER BY fund
"""


@check("The September NAVs as on the statements and as believed now", concept="sql.point_in_time",
       feedback="A version counts from its known_from, inclusive, until its known_to, exclusive. On 5 October "
       "Larchmere's flash estimate had just been replaced, Blackthorn's correction had not yet arrived, and "
       "Saltmarsh had reported nothing for September.")
def statement_and_now(s):
    s.expect_result(rows=ROWS, columns=COLUMNS, ordered=True)


@check("A fund with no NAV by the statement date shows NULL, and still appears", category="edge",
       concept="sql.null_semantics",
       feedback="Saltmarsh's September NAV arrived on 8 October, after the statements. Its statement_nav is "
       "NULL, not missing: filtering the rows by the statement date in WHERE removes the fund altogether. "
       "Put the date test inside the aggregate (or a LEFT JOIN) so that the fund keeps its row.")
def no_nav_yet(s):
    funds = s.result.column("fund") if s.result is not None else []
    expect.true("Saltmarsh Real Estate Fund" in funds,
                "Saltmarsh Real Estate Fund is missing from your result. It has a September NAV, even though it arrived after the statements.")


@check("The query reads the dates rather than knowing the answer", category="edge", concept="sql.point_in_time",
       feedback="The checks move a correction to arrive on the statement day itself, add a correction that "
       "arrives later, and close a NAV on the statement day. A query that tests known_from and known_to "
       "follows; one with the figures or fund names written into it does not.")
def from_the_dates(s):
    s.expect_rerun(
        """UPDATE fund_navs SET known_to = '2026-10-05' WHERE fund = 'Blackthorn Private Credit II' AND known_from = '2026-10-02';
           UPDATE fund_navs SET known_from = '2026-10-05' WHERE fund = 'Blackthorn Private Credit II' AND known_from = '2026-10-20';
           UPDATE fund_navs SET known_to = '2026-11-02' WHERE fund = 'Tidemoor Growth Equity I' AND month_end = '2026-09-30';
           INSERT INTO fund_navs VALUES ('Tidemoor Growth Equity I', '2026-09-30', 1.5310, '2026-11-02', NULL);""",
        REFERENCE,
        ordered=True,
    )
