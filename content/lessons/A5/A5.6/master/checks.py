import sqlite3

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["security_id", "fiscal_year", "basis", "known_from", "known_to", "revenue_m", "net_income_m", "total_equity_m"]
FINAL_COLUMNS = ["name", "fiscal_year", "basis", "known_from", "revenue_m", "net_income_m", "total_equity_m"]
# Worked by hand from the archive: what the firm held on 24 April 2025.
FINAL_ROWS = [
    ("Garrowby Bank", 2024, "as_reported", "2025-03-13", 27872.43, 5041.6, 52436.21),
    ("Kimber Paper", 2024, "as_reported", "2025-03-20", 2472.85, 341.95, 1126.09),
    ("Marlowe Instruments", 2023, "restated", "2025-02-06", 598.1, 49.9, 401.8),
]
# Every version, by hand: (security_id, fiscal_year, basis, known_from, known_to).
VERSIONS = [
    (1, 2023, "as_reported", "2024-03-14", None),
    (1, 2024, "as_reported", "2025-03-13", None),
    (1, 2025, "as_reported", "2026-03-12", None),
    (2, 2023, "as_reported", "2024-03-21", None),
    (2, 2024, "as_reported", "2025-03-20", "2025-11-04"),
    (2, 2024, "restated", "2025-11-04", None),
    (2, 2025, "as_reported", "2026-03-19", None),
    (3, 2023, "as_reported", "2024-04-11", "2024-09-26"),
    (3, 2023, "restated", "2024-09-26", "2025-02-06"),
    (3, 2023, "restated", "2025-02-06", None),
    (3, 2024, "as_reported", "2025-05-08", None),
    (3, 2025, "as_reported", "2026-04-09", None),
    (4, 2025, "as_reported", "2026-04-23", None),
]

TOO_STRICT = (
    "Eleanor's rules allow this, so a design that refuses it is stricter than specified. A key on "
    "(security_id, fiscal_year) alone, for instance, leaves no room for a restatement."
)
AS_OF = (
    "SELECT basis, net_income_m FROM fundamentals_pit WHERE security_id = ? AND fiscal_year = ? "
    "AND known_from <= ? AND (known_to IS NULL OR ? < known_to)"
)


class Trial:
    """Reads and writes made by a check, inside a savepoint that is always rolled back."""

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
            return [tuple(row) for row in self.db.execute(sql, params).fetchall()]
        except sqlite3.Error as error:
            raise CheckFailed(f"I could not read fundamentals_pit ({error}). Is it named as specified?") from None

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

    def as_of(self, day, security_id, fiscal_year):
        return self.rows(AS_OF, (security_id, fiscal_year, day, day))


INSERT = (
    "INSERT INTO fundamentals_pit (security_id, fiscal_year, basis, known_from, known_to, revenue_m, net_income_m, "
    "total_equity_m) VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
)


@check(
    "fundamentals_pit has exactly the specified columns",
    concept="sql.normal_forms",
    feedback="A version is identified by its security, fiscal year and the day it became known. The name and "
    "sector depend on the security alone and already live in `securities`.",
)
def table(s):
    found = [row[1].lower() for row in s.query("PRAGMA table_info(fundamentals_pit)").rows]
    expect.true(found, "There is no table called `fundamentals_pit`.")
    extra = [name for name in found if name not in COLUMNS]
    missing = [name for name in COLUMNS if name not in found]
    expect.true(not missing, f"`fundamentals_pit` has no column `{missing[0] if missing else ''}`.")
    expect.true(not extra, f"`fundamentals_pit` has a column `{extra[0] if extra else ''}` that the specification does not list.")


@check(
    "One version per document, each known until the next arrives",
    concept="sql.point_in_time",
    feedback="Number each security's documents for a fiscal year in order of arrival: the first is "
    "'as_reported', the rest 'restated'. `known_to` is the `received_on` of the next document for the same "
    "security and year, which `LEAD(received_on)` over that window gives, and NULL for the last.",
)
def versions(s):
    with Trial(s) as trial:
        found = sorted(trial.rows("SELECT security_id, fiscal_year, basis, known_from, known_to FROM fundamentals_pit"),
                       key=lambda row: (row[0], row[1], row[3]))
        expect.equal(len(found), 13, what="the number of versions in fundamentals_pit")
        for got, want in zip(found, VERSIONS):
            if got != want:
                raise CheckFailed(
                    f"The version {short(want)} (security_id, fiscal_year, basis, known_from, known_to) is "
                    f"{short(got)} in your table."
                )


@check(
    "Today's current versions agree with fundamentals_current, and nothing given has changed",
    concept="sql.point_in_time",
    feedback="The rows whose `known_to` is NULL are today's figures, so they must match what the loader "
    "left in `fundamentals_current`. Read the given tables; write only to your own.",
)
def today(s):
    current = s.query(
        "SELECT security_id, fiscal_year, revenue_m, net_income_m, total_equity_m FROM fundamentals_current "
        "ORDER BY security_id, fiscal_year", fresh=True,
    ).rows
    with Trial(s) as trial:
        mine = trial.rows(
            "SELECT security_id, fiscal_year, revenue_m, net_income_m, total_equity_m FROM fundamentals_pit "
            "WHERE known_to IS NULL ORDER BY security_id, fiscal_year"
        )
        expect.equal(mine, [tuple(row) for row in current], what="the current versions in fundamentals_pit")
        for name, order in [("fundamentals_current", "security_id, fiscal_year"), ("filings", "filing_id"), ("securities", "security_id")]:
            before = s.query(f"SELECT * FROM {name} ORDER BY {order}", fresh=True).rows
            expect.true(trial.rows(f"SELECT * FROM {name} ORDER BY {order}") == [tuple(r) for r in before], f"`{name}` has been changed.")


@check(
    "The answer to Eleanor's question about 24 April 2025",
    concept="sql.point_in_time",
    feedback="Keep the versions known that day (`known_from <= '2025-04-24'` and `known_to` NULL or later), "
    "then the newest fiscal year per security. Marlowe's 2024 report arrived in May, so on that day its "
    "newest year was 2023, twice restated; Kimber's restatement came in November; Merrow was unknown.",
)
def committee_day(s):
    s.expect_result(rows=FINAL_ROWS, columns=FINAL_COLUMNS, ordered=True)


@check(
    "A restatement made by the documented procedure is accepted and changes only the future",
    concept="sql.point_in_time",
    feedback="Closing the current version (`UPDATE ... SET known_to = ...`) and adding a new row must both be "
    "allowed, and afterwards the day before the restatement must still show the old figure.",
)
def restatement_procedure(s):
    with Trial(s) as trial:
        trial.accepted(
            "UPDATE fundamentals_pit SET known_to = '2026-12-01' WHERE security_id = 1 AND fiscal_year = 2025 AND known_to IS NULL",
            (), "Closing Garrowby's current 2025 version on 2026-12-01",
        )
        trial.accepted(INSERT, (1, 2025, "restated", "2026-12-01", None, 29004.78, 5120.4, 53690.0),
                       "Garrowby's restated 2025 figures, known from 2026-12-01")
        expect.equal(trial.as_of("2026-11-30", 1, 2025), [("as_reported", 5379.13)], what="Garrowby's 2025 net income as known on 2026-11-30")
        expect.equal(trial.as_of("2026-12-01", 1, 2025), [("restated", 5120.4)], what="Garrowby's 2025 net income as known on 2026-12-01")


@check(
    "The rules about versions are enforced by the database",
    concept="sql.constraints",
    feedback="A composite `PRIMARY KEY (security_id, fiscal_year, known_from)`; `CHECK (known_to IS NULL OR "
    "known_to > known_from)`; and two partial unique indexes on `(security_id, fiscal_year)`, one `WHERE "
    "known_to IS NULL` and one `WHERE basis = 'as_reported'`.",
)
def version_rules(s):
    with Trial(s) as trial:
        trial.accepted(INSERT, (4, 2024, "as_reported", "2026-04-23", None, 170.5, -3.2, 229.1),
                       "Merrow's 2024 figures, received with its first annual report")
        trial.refused(INSERT, (1, 2025, "restated", "2026-12-01", None, 29004.78, 5120.4, 53690.0),
                      "A second current version of Garrowby's 2025 figures, added without closing the first",
                      "Only one version of a security's fiscal year can be current.")
        trial.refused(INSERT, (2, 2024, "as_reported", "2025-03-21", "2025-03-22", 2472.85, 340.0, 1126.09),
                      "A second as-reported version of Kimber's 2024 figures",
                      "A fiscal year is reported once; every later version is a restatement.")
        trial.refused(INSERT, (2, 2024, "restated", "2025-11-04", "2025-12-01", 2472.85, 300.0, 1080.0),
                      "A second version of Kimber's 2024 figures known from 2025-11-04",
                      "Two versions of the same security and year cannot become known on the same day.")
        trial.refused(INSERT, (3, 2024, "restated", "2025-06-01", "2025-05-30", 655.8, 60.0, 450.0),
                      "A version whose known_to is earlier than its known_from", "known_to must be later than known_from.")


@check(
    "Every value is checked: security, basis, required values, numbers",
    concept="sql.constraints",
    feedback="`REFERENCES securities (security_id)`, `CHECK (basis IN ('as_reported', 'restated'))`, `NOT "
    "NULL` on everything except `known_to`, `CHECK (revenue_m >= 0)`, and a `STRICT` table so that text "
    "cannot pose as a figure.",
)
def value_rules(s):
    with Trial(s) as trial:
        trial.accepted(INSERT, (4, 2024, "as_reported", "2026-04-23", None, 170.5, -3.2, 229.1),
                       "Merrow's 2024 figures, a loss, received with its first annual report")
        trial.refused(INSERT, (99, 2025, "as_reported", "2026-05-01", None, 10.0, 1.0, 5.0),
                      "Figures for security 99, which is not in the master", "Every version belongs to a security on file.")
        trial.refused(INSERT, (4, 2023, "estimate", "2026-05-01", None, 150.0, 10.0, 200.0),
                      "A version with basis 'estimate'", "The basis is 'as_reported' or 'restated'.")
        trial.refused(INSERT, (4, 2023, "as_reported", None, None, 150.0, 10.0, 200.0),
                      "A version with no known_from", "Every version has the day it became known.")
        trial.refused(INSERT, (4, 2023, "as_reported", "2026-05-01", None, 150.0, None, 200.0),
                      "A version with no net income", "Every figure is required.")
        trial.refused(INSERT, (4, 2023, "as_reported", "2026-05-01", None, "n/a", 10.0, 200.0),
                      "A revenue of 'n/a'", "A figure must be a number.")
        trial.refused(INSERT, (4, 2023, "as_reported", "2026-05-01", None, -150.0, 10.0, 200.0),
                      "A negative revenue", "Revenue is never negative.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.point_in_time",
    feedback="A hidden question asks what was known on the very day a restatement arrived, and on the day "
    "before. A version is known from its `known_from` inclusive until its `known_to` exclusive, so on the day "
    "a restatement arrives the new figure, and only the new figure, is the firm's.",
)
def restatement_day(s):
    with Trial(s) as trial:
        expect.equal(trial.as_of("2025-11-03", 2, 2024), [("as_reported", 341.95)], what="a figure as known the day before a restatement")
        expect.equal(trial.as_of("2025-11-04", 2, 2024), [("restated", 303.31)], what="a figure as known on the day of a restatement")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.point_in_time",
    feedback="A hidden question walks through a fiscal year that was restated twice. Each version must end "
    "exactly where the next begins, so that every day has exactly one answer, and only the first version is "
    "'as_reported'.",
)
def twice_restated(s):
    with Trial(s) as trial:
        for day, want in [
            ("2024-04-10", []),
            ("2024-04-11", [("as_reported", 58.3)]),
            ("2024-09-25", [("as_reported", 58.3)]),
            ("2024-09-26", [("restated", 51.7)]),
            ("2025-02-05", [("restated", 51.7)]),
            ("2025-02-06", [("restated", 49.9)]),
            ("2026-11-30", [("restated", 49.9)]),
        ]:
            expect.equal(trial.as_of(day, 3, 2023), want, what="a twice-restated figure, as known on one of the days")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.point_in_time",
    feedback="Hidden questions ask about days before anything was known: before a company's first report, "
    "and before the firm had heard of a newly listed security. The honest answer is no row at all, not a row "
    "of NULLs and not the figure that arrived later.",
)
def nothing_known_yet(s):
    with Trial(s) as trial:
        before = trial.rows(
            "SELECT COUNT(*) FROM fundamentals_pit WHERE known_from <= '2024-03-13' AND (known_to IS NULL OR '2024-03-13' < known_to)"
        )[0][0]
        expect.equal(before, 0, what="the number of versions known before the first report arrived")
        expect.equal(trial.as_of("2026-04-22", 4, 2025), [], what="a newly listed company's figures, the day before its first report")
        expect.equal(trial.as_of("2026-04-23", 4, 2025), [("as_reported", 21.35)], what="its figures on the day the report arrived")
