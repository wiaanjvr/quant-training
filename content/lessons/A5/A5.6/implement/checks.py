import sqlite3

from qcheck import CheckFailed, check, expect, short

SPEC = {
    "analysts": ["analyst_id", "name", "email"],
    "companies": ["ticker", "name", "sector", "currency", "analyst_id"],
    "annual_results": ["ticker", "fiscal_year", "revenue_m", "net_income_m"],
}
FINAL_COLUMNS = ["ticker", "name", "sector", "analyst", "years"]
# Worked by hand from the sheet: the latest fiscal year's row wins, Windrush has no results yet.
FINAL_ROWS = [
    ("CDG", "Cinder Gas", "Energy", "Kwame Asante", 3),
    ("ELB", "Elmstead Biosciences", "Healthcare", "Freya Halvorsen", 3),
    ("GRB", "Garrowby Bank", "Financials", "Kwame Asante", 3),
    ("KMP", "Kimber Paper", "Materials", "Freya Halvorsen", 3),
    ("SLH", "Silverton Household", "Consumer Staples", "Kwame Asante", 3),
    ("WRW", "Windrush Water", "Utilities", "Freya Halvorsen", 0),
]
COMPANIES = [
    ("CDG", "Cinder Gas", "Energy", "ZAR"),
    ("ELB", "Elmstead Biosciences", "Healthcare", "USD"),
    ("GRB", "Garrowby Bank", "Financials", "GBP"),
    ("KMP", "Kimber Paper", "Materials", "USD"),
    ("SLH", "Silverton Household", "Consumer Staples", "EUR"),
    ("WRW", "Windrush Water", "Utilities", "ZAR"),
]

TOO_STRICT = (
    "The specification allows this row, so a design that refuses it is stricter than the rules. Check that "
    "every foreign key points at a column that is a primary key or UNIQUE (otherwise SQLite reports a "
    "'foreign key mismatch' on every insert) and that no CHECK forbids more than it should."
)


class Trial:
    """Writes made by a check, inside a savepoint that is always rolled back."""

    def __init__(self, s):
        if s.db is None:
            raise CheckFailed("Your script did not leave a database to inspect.")
        self.db = s.db

    def __enter__(self):
        self.db.execute("SAVEPOINT check_trial")
        return self

    def __exit__(self, *exc):
        self.db.execute("ROLLBACK TO check_trial")
        self.db.execute("RELEASE check_trial")
        return False

    def run(self, sql, params=()):
        try:
            self.db.execute(sql, params)
            return None
        except sqlite3.Error as error:
            return str(error)

    def rows(self, sql, params=()):
        try:
            return self.db.execute(sql, params).fetchall()
        except sqlite3.Error as error:
            raise CheckFailed(f"I could not read your tables ({error}). Are they named as specified?") from None

    def accepted(self, sql, params, what):
        error = self.run(sql, params)
        if error is not None:
            raise CheckFailed(f"{what} should be accepted, but the database refused it: {error}. {TOO_STRICT}")

    def refused(self, sql, params, what, why):
        error = self.run(sql, params)
        if error is None:
            raise CheckFailed(f"{what} was accepted. {why}")
        if "no such table" in error or "no such column" in error or "has no column" in error:
            raise CheckFailed(f"I could not test your design: {error}. Are the tables and columns named as specified?")


def columns_of(s, table):
    return [row[1].lower() for row in s.query(f"PRAGMA table_info({table})").rows]


def analyst_id(trial, name):
    found = trial.rows("SELECT analyst_id FROM analysts WHERE name = ?", (name,))
    if len(found) != 1:
        raise CheckFailed(f"`analysts` should hold exactly one row for {name}; it holds {len(found)}.")
    return found[0][0]


@check(
    "Three tables, with exactly the specified columns",
    concept="sql.normal_forms",
    feedback="Each column belongs in the table whose key it depends on. A company's sector depends on the "
    "company alone, so it belongs in `companies`; repeated on every result it is the update anomaly again. "
    "An analyst's email depends on the analyst, so it belongs in `analysts`.",
)
def tables(s):
    for table, wanted in SPEC.items():
        found = columns_of(s, table)
        expect.true(found, f"There is no table called `{table}`.")
        extra = [name for name in found if name not in wanted]
        missing = [name for name in wanted if name not in found]
        expect.true(not missing, f"`{table}` has no column `{missing[0] if missing else ''}`.")
        expect.true(
            not extra,
            f"`{table}` has a column `{extra[0] if extra else ''}` that the specification does not list.",
        )


@check(
    "Each fact once: 2 analysts, 6 companies, 15 results",
    concept="sql.normal_forms",
    feedback="One row per analyst, one per company, one per company per fiscal year. Picking each analyst's "
    "or company's newest row with `ROW_NUMBER()` gives one row however many versions the sheet holds; "
    "`DISTINCT` drops a result typed in twice; and a row with no fiscal year is not a result.",
)
def one_row_per_fact(s):
    with Trial(s) as trial:
        counts = {table: trial.rows(f"SELECT COUNT(*) FROM {table}")[0][0] for table in SPEC}
        expect.true(
            counts["analysts"] == 2,
            f"`analysts` holds {counts['analysts']} rows; the sheet names 2 analysts. "
            + ("Kwame Asante appears under two email addresses: keep the one on his latest row." if counts["analysts"] == 3 else ""),
        )
        expect.true(
            counts["companies"] == 6,
            f"`companies` holds {counts['companies']} rows; the sheet covers 6 companies. "
            "Clean the tickers before grouping: ' kmp' and 'KMP ' are the same company.",
        )
        if counts["annual_results"] == 16:
            raise CheckFailed("`annual_results` holds 16 rows: Silverton's 2023 result was typed in twice and should be loaded once.")
        expect.true(
            counts["annual_results"] == 15,
            f"`annual_results` holds {counts['annual_results']} rows; the sheet holds 15 results (five companies, "
            "three years each). Windrush Water's row has no fiscal year and is not a result.",
        )


@check(
    "The latest fiscal year's row wins, and tickers are clean",
    concept="ds.data_cleaning",
    feedback="The sheet was corrected on its newest rows only: Kimber's reclassification, Silverton's "
    "shorter name, Kwame's new address. Rank each company's (or analyst's) rows by fiscal year, newest "
    "first, and keep the first. `UPPER(TRIM(ticker))` cleans the tickers.",
)
def latest_row_wins(s):
    with Trial(s) as trial:
        found = trial.rows("SELECT ticker, name, sector, currency FROM companies ORDER BY ticker")
        for got, want in zip(found, COMPANIES):
            expect.true(tuple(got) == want, f"In `companies` the row for {want[0]} is {short(tuple(got))}; it should be {short(want)}.")
        expect.equal([tuple(row) for row in found], COMPANIES, what="the rows of companies (ticker, name, sector, currency)")
        tickers = [row[0] for row in trial.rows("SELECT DISTINCT ticker FROM annual_results ORDER BY ticker")]
        expect.equal(tickers, ["CDG", "ELB", "GRB", "KMP", "SLH"], what="the tickers in annual_results")
        email = trial.rows("SELECT email FROM analysts WHERE name = 'Kwame Asante'")
        expect.true(
            email == [("kwame.asante@valeharrow.example",)],
            f"Kwame Asante's email in `analysts` is {short([row[0] for row in email])}; his latest rows give "
            "kwame.asante@valeharrow.example.",
        )


@check(
    "The final query lists every company with its number of years on record",
    concept="sql.relational_model",
    feedback="An inner join to `annual_results` drops Windrush Water, which has no results yet. A `LEFT "
    "JOIN` keeps it, and `COUNT(r.fiscal_year)` counts only real results, giving 0. `COUNT(*)` would count "
    "the empty row and give 1.",
)
def final_query(s):
    s.expect_result(rows=FINAL_ROWS, columns=FINAL_COLUMNS, ordered=True)


@check(
    "companies refuses a repeated or missing ticker, a missing name, an unknown currency or analyst",
    concept="sql.constraints",
    feedback="`ticker TEXT NOT NULL PRIMARY KEY`: in an ordinary SQLite table a text primary key accepts "
    "NULL unless you say NOT NULL (or make the table STRICT). `NOT NULL` on the other columns, a `CHECK "
    "(currency IN (...))`, and `analyst_id ... REFERENCES analysts (analyst_id)` do the rest.",
)
def company_rules(s):
    with Trial(s) as trial:
        freya = analyst_id(trial, "Freya Halvorsen")
        insert = "INSERT INTO companies (ticker, name, sector, currency, analyst_id) VALUES (?, ?, ?, ?, ?)"
        trial.accepted(insert, ("HAL", "Halden Mills", "Industrials", "GBP", freya), "A new company with no results yet")
        trial.refused(insert, ("KMP", "Kimber Paper", "Materials", "USD", freya), "A second company with the ticker KMP",
                      "The ticker identifies a company, so it must be unique.")
        trial.refused(insert, (None, "Nameless Holdings", "Industrials", "GBP", freya), "A company with no ticker",
                      "A company without a ticker cannot be referred to by anything.")
        trial.refused(insert, ("NNM", None, "Industrials", "GBP", freya), "A company with no name", "Every company has a name.")
        trial.refused(insert, ("CHX", "Chalet Foods", "Consumer Staples", "CHF", freya), "A company in Swiss francs",
                      "The currency must be USD, GBP, EUR or ZAR.")
        trial.refused(insert, ("UNK", "Unknown Analyst plc", "Energy", "USD", 999), "A company whose analyst_id is 999",
                      "Every company's analyst must be on file in `analysts`.")
        trial.refused(insert, ("NOA", "No Analyst plc", "Energy", "USD", None), "A company with no analyst",
                      "Every company has an analyst.")


@check(
    "annual_results allows one result per company per year, for companies on file",
    concept="sql.constraints",
    feedback="A composite `PRIMARY KEY (ticker, fiscal_year)`, a foreign key to `companies`, `NOT NULL` "
    "on the year and both figures, and `CHECK (revenue_m >= 0)`. Net income can be negative: a loss is a "
    "fact, not an error.",
)
def result_rules(s):
    with Trial(s) as trial:
        insert = "INSERT INTO annual_results (ticker, fiscal_year, revenue_m, net_income_m) VALUES (?, ?, ?, ?)"
        trial.accepted(insert, ("KMP", 2026, 2510.0, 281.5), "Kimber's 2026 result")
        trial.accepted(insert, ("WRW", 2025, 892.86, -12.4), "Windrush's first result, a loss")
        trial.refused(insert, ("KMP", 2025, 2495.71, 276.6), "A second 2025 result for Kimber",
                      "One result per company per fiscal year.")
        trial.refused(insert, ("ZZZ", 2025, 100.0, 10.0), "A result for the ticker ZZZ, which is not a company",
                      "A result must belong to a company on file.")
        trial.refused(insert, ("ELB", 2026, None, -400.0), "A result with no revenue", "Revenue is required.")
        trial.refused(insert, ("ELB", None, 1200.0, -400.0), "A result with no fiscal year", "The fiscal year is required.")
        trial.refused(insert, ("GRB", 2026, -5.0, 100.0), "A negative revenue", "Revenue is never negative.")


@check(
    "A figure must be a number: 'n/a' is refused",
    category="edge",
    concept="py.validation",
    feedback="SQLite's type affinity lets an ordinary REAL column store the text 'n/a', and `CHECK "
    "(revenue_m >= 0)` passes it, because text sorts above every number. Declare the tables `STRICT`, or "
    "add `CHECK (typeof(revenue_m) = 'real')`. In PostgreSQL the column type alone would refuse it.",
)
def numbers_are_numbers(s):
    with Trial(s) as trial:
        insert = "INSERT INTO annual_results (ticker, fiscal_year, revenue_m, net_income_m) VALUES (?, ?, ?, ?)"
        trial.refused(insert, ("KMP", 2026, "n/a", 281.5), "A revenue of 'n/a'", "A figure column must hold a number.")
        trial.refused(insert, ("SLH", 2026, 9400.0, "loss"), "A net income of 'loss'", "A figure column must hold a number.")


@check(
    "analysts refuses a shared or missing email",
    concept="sql.constraints",
    feedback="`email TEXT NOT NULL UNIQUE`. With the email in `analysts`, a change of address is one row; "
    "the constraint makes sure it cannot quietly become two.",
)
def analyst_rules(s):
    with Trial(s) as trial:
        # Supply the id, so that any way of numbering analysts (a rowid alias or not) can be tested.
        next_id = trial.rows("SELECT COALESCE(MAX(analyst_id), 0) + 1 FROM analysts")[0][0]
        insert = "INSERT INTO analysts (analyst_id, name, email) VALUES (?, ?, ?)"
        trial.accepted(insert, (next_id, "Ines Moreau", "ines.moreau@valeharrow.example"), "A new analyst")
        trial.refused(insert, (next_id + 1, "F. Halvorsen", "freya.halvorsen@valeharrow.example"),
                      "A second analyst with Freya's email", "No two analysts share an email.")
        trial.refused(insert, (next_id + 2, "Tomas Brandt", None), "An analyst with no email", "Every analyst has an email.")


@check(
    "Results never take their company with them, and a company with results cannot be deleted",
    category="edge",
    concept="sql.normal_forms",
    feedback="This is the delete anomaly, gone: deleting a company's results leaves the company, because its "
    "details live in `companies`. The foreign key's default action refuses to delete a company that results "
    "still refer to; `ON DELETE CASCADE` would delete the results with it, which a research record never wants.",
)
def deleting(s):
    with Trial(s) as trial:
        trial.refused("DELETE FROM companies WHERE ticker = 'KMP'", (), "Deleting Kimber Paper while it has results",
                      "Its results would be left pointing at nothing, or deleted with it.")
        left = trial.rows("SELECT COUNT(*) FROM annual_results WHERE ticker = 'KMP'")[0][0]
        expect.true(left == 3, f"After an attempt to delete Kimber, `annual_results` holds {left} of its 3 results.")
        trial.accepted("DELETE FROM annual_results WHERE ticker = 'KMP'", (), "Deleting Kimber's results")
        kept = trial.rows("SELECT COUNT(*) FROM companies WHERE ticker = 'KMP'")[0][0]
        expect.true(kept == 1, "After Kimber's results were deleted, Kimber should still be in `companies`.")
        trial.accepted("DELETE FROM companies WHERE ticker = 'WRW'", (), "Deleting Windrush Water, which has no results")


@check(
    "research_sheet is exactly as it was imported",
    category="quality",
    concept="ds.data_cleaning",
    feedback="Clean on the way out of the sheet, not in it: `UPPER(TRIM(ticker))` in the `SELECT`, never an "
    "`UPDATE` of the source. The sheet is the evidence of what the firm used to believe.",
)
def evidence_untouched(s):
    order = "ORDER BY ticker, fiscal_year, company, analyst_email"
    before = s.query(f"SELECT * FROM research_sheet {order}", fresh=True).rows
    with Trial(s) as trial:
        after = [tuple(row) for row in trial.rows(f"SELECT * FROM research_sheet {order}")]
    expect.true(after == before, "`research_sheet` has been changed. Read from it; write only to your new tables.")
