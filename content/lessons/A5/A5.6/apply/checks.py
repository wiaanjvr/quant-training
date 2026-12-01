import sqlite3

from qcheck import CheckFailed, check, expect, short

SPEC = {
    "securities": ["security_id", "name", "sector", "currency"],
    "tickers": ["security_id", "ticker", "valid_from", "valid_to"],
    "prices": ["security_id", "date", "close"],
}
# The ticker periods, worked out by hand from the vendor's history: valid_to is the day after last_day.
PERIODS = [
    ("Aldermoor Systems", "ALD", "2009-05-14", None),
    ("Kimber Paper", "KMP", "1998-02-23", None),
    ("Marlowe Instruments", "MRL", "2011-04-04", "2025-05-31"),
    ("Marlowe Instruments", "MWI", "2025-06-02", None),
    ("Merrow Resources", "MRL", "2026-03-02", None),
]
# Marlowe's month ends as the vendor delivered them, with the ticker in use on each date.
MARLOWE = [
    ('2022-06-30', 'MRL', 19.78), ('2022-07-29', 'MRL', 19.6), ('2022-08-31', 'MRL', 18.42),
    ('2022-09-30', 'MRL', 18.74), ('2022-10-31', 'MRL', 19.19), ('2022-11-30', 'MRL', 16.17),
    ('2022-12-30', 'MRL', 15.7), ('2023-01-31', 'MRL', 16.09), ('2023-02-28', 'MRL', 15.96),
    ('2023-03-31', 'MRL', 16.28), ('2023-04-28', 'MRL', 14.64), ('2023-05-31', 'MRL', 12.75),
    ('2023-06-30', 'MRL', 13.14), ('2023-07-31', 'MRL', 14.4), ('2023-08-31', 'MRL', 14.92),
    ('2023-09-29', 'MRL', 16.85), ('2023-10-31', 'MRL', 16.09), ('2023-11-30', 'MRL', 15.89),
    ('2023-12-29', 'MRL', 16.48), ('2024-01-31', 'MRL', 16.68), ('2024-02-29', 'MRL', 17.26),
    ('2024-03-29', 'MRL', 17.01), ('2024-04-30', 'MRL', 16.21), ('2024-05-31', 'MRL', 15.56),
    ('2024-06-28', 'MRL', 14.38), ('2024-07-31', 'MRL', 14.9), ('2024-08-30', 'MRL', 15.85),
    ('2024-09-30', 'MRL', 16.86), ('2024-10-31', 'MRL', 17.56), ('2024-11-29', 'MRL', 17.93),
    ('2024-12-31', 'MRL', 17.74), ('2025-01-31', 'MRL', 17.28), ('2025-02-28', 'MRL', 18.12),
    ('2025-03-31', 'MRL', 19.11), ('2025-04-30', 'MRL', 19.16), ('2025-05-30', 'MRL', 19.19),
    ('2025-06-30', 'MWI', 18.67), ('2025-07-31', 'MWI', 17.57), ('2025-08-29', 'MWI', 18.93),
    ('2025-09-30', 'MWI', 19.05), ('2025-10-31', 'MWI', 20.49), ('2025-11-28', 'MWI', 20.62),
    ('2025-12-31', 'MWI', 19.89), ('2026-01-30', 'MWI', 19.32), ('2026-02-27', 'MWI', 18.24),
    ('2026-03-31', 'MWI', 19.72), ('2026-04-30', 'MWI', 20.26), ('2026-05-29', 'MWI', 21.55),
    ('2026-06-30', 'MWI', 21.32), ('2026-07-31', 'MWI', 21.45), ('2026-08-31', 'MWI', 22.18),
    ('2026-09-30', 'MWI', 21.86), ('2026-10-30', 'MWI', 22.33),
]

TOO_STRICT = (
    "The specification allows this row, so a design that refuses it is stricter than the rules. A "
    "`UNIQUE (ticker)` would forbid a ticker from ever passing to another security; a foreign key that "
    "points at a column that is not a key makes SQLite report a 'foreign key mismatch' on every insert."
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
            return [tuple(row) for row in self.db.execute(sql, params).fetchall()]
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


def security(trial, name):
    found = trial.rows("SELECT security_id FROM securities WHERE name = ?", (name,))
    if len(found) != 1:
        raise CheckFailed(f"`securities` should hold exactly one row for {name}; it holds {len(found)}.")
    return found[0][0]


def owner_on(trial, ticker, day):
    return sorted(
        row[0]
        for row in trial.rows(
            "SELECT s.name FROM tickers AS t JOIN securities AS s ON s.security_id = t.security_id "
            "WHERE t.ticker = ? AND t.valid_from <= ? AND (t.valid_to IS NULL OR ? < t.valid_to)",
            (ticker, day, day),
        )
    )


@check(
    "Three tables, with exactly the specified columns",
    concept="sql.security_master",
    feedback="Prices refer to `security_id`, not to a ticker: a ticker lives in `tickers`, with the period "
    "it was used for, and nowhere else.",
)
def tables(s):
    for table, wanted in SPEC.items():
        found = [row[1].lower() for row in s.query(f"PRAGMA table_info({table})").rows]
        expect.true(found, f"There is no table called `{table}`.")
        extra = [name for name in found if name not in wanted]
        missing = [name for name in wanted if name not in found]
        expect.true(not missing, f"`{table}` has no column `{missing[0] if missing else ''}`.")
        expect.true(not extra, f"`{table}` has a column `{extra[0] if extra else ''}` that the specification does not list.")


@check(
    "One security per company, and five ticker periods with half-open dates",
    concept="sql.security_master",
    feedback="One security per company, whatever it has been called. The vendor's `last_day` is the last "
    "day of trading, inclusive; `valid_to` is exclusive, so it is the day after: `date(last_day, '+1 day')`.",
)
def securities_and_tickers(s):
    with Trial(s) as trial:
        names = sorted(row[0] for row in trial.rows("SELECT name FROM securities"))
        expect.equal(
            names, ["Aldermoor Systems", "Kimber Paper", "Marlowe Instruments", "Merrow Resources"],
            what="the names in securities",
        )
        periods = sorted(trial.rows(
            "SELECT s.name, t.ticker, t.valid_from, t.valid_to FROM tickers AS t "
            "JOIN securities AS s ON s.security_id = t.security_id"
        ), key=lambda row: (row[0], row[2]))
        for got, want in zip(periods, PERIODS):
            if got != want:
                raise CheckFailed(f"The ticker period {short(want)} (name, ticker, valid_from, valid_to) is {short(got)} in your tables.")
        expect.equal(len(periods), len(PERIODS), what="the number of ticker periods")


@check(
    "Every usable close is loaded once, by the security that held its ticker that day",
    concept="sql.join_cardinality",
    feedback="Join each legacy close to `tickers` on the ticker *and* the period: `valid_from <= date AND "
    "(valid_to IS NULL OR date < valid_to)`. On the ticker alone, every MRL close matches two securities "
    "and is loaded twice, once for each.",
)
def prices_once(s):
    with Trial(s) as trial:
        total = trial.rows("SELECT COUNT(*) FROM prices WHERE typeof(close) IN ('real', 'integer')")[0][0]
        if total > 132:
            raise CheckFailed(
                f"`prices` holds {total} rows; the legacy table holds 132 usable closes. Some closes were loaded "
                "for more than one security."
            )
        counts = dict(trial.rows(
            "SELECT s.name, COUNT(*) FROM prices AS p JOIN securities AS s ON s.security_id = p.security_id "
            "WHERE typeof(p.close) IN ('real', 'integer') GROUP BY s.name"
        ))
        want = {"Aldermoor Systems": 35, "Kimber Paper": 36, "Marlowe Instruments": 53, "Merrow Resources": 8}
        for name, number in want.items():
            expect.true(
                counts.get(name) == number,
                f"{name} has {counts.get(name, 0)} closes in `prices`; it should have {number}.",
            )


@check(
    "A close that is not a number is left behind",
    category="edge",
    concept="py.validation",
    feedback="The vendor sent 'n/a' for Aldermoor on 2024-07-31. In an ordinary table a REAL column stores "
    "it as text and `CHECK (close > 0)` passes it, because text sorts above every number. Filter it out "
    "when loading (`typeof(close)`), and make the table `STRICT` so that nothing can put it back.",
)
def not_a_number(s):
    with Trial(s) as trial:
        kinds = trial.rows("SELECT DISTINCT typeof(close) FROM prices")
        expect.true(kinds == [("real",)], f"`prices.close` holds values of type {short(sorted(k[0] for k in kinds))}; every close should be a real number.")
        missing = trial.rows(
            "SELECT COUNT(*) FROM prices AS p JOIN securities AS s ON s.security_id = p.security_id "
            "WHERE s.name = 'Aldermoor Systems' AND p.date = '2024-07-31'"
        )[0][0]
        expect.true(missing == 0, "Aldermoor's close of 'n/a' on 2024-07-31 was loaded as a price.")


@check(
    "Marlowe Instruments' whole history, under both tickers",
    concept="sql.security_master",
    feedback="Select Marlowe's prices by its security, then join each one to the ticker period that "
    "contains its date. Before June 2025 that is MRL, afterwards MWI, and the 36 MRL closes are back.",
)
def marlowe_history(s):
    s.expect_result(rows=MARLOWE, columns=["date", "ticker", "close"], ordered=True)


@check(
    "prices refuses a second close for a day, an unknown security, and a close that is not a positive number",
    concept="sql.constraints",
    feedback="`PRIMARY KEY (security_id, date)`, a foreign key to `securities`, `close REAL NOT NULL CHECK "
    "(close > 0)`, in a `STRICT` table so that text cannot pass as a number.",
)
def price_rules(s):
    with Trial(s) as trial:
        marlowe = security(trial, "Marlowe Instruments")
        insert = "INSERT INTO prices (security_id, date, close) VALUES (?, ?, ?)"
        trial.accepted(insert, (marlowe, "2026-11-30", 22.9), "Marlowe's close for 30 November 2026")
        trial.refused(insert, (marlowe, "2026-10-30", 22.5), "A second close for Marlowe on 2026-10-30", "One close per security per day.")
        trial.refused(insert, (999, "2026-10-30", 10.0), "A close for security 999, which does not exist", "A close must belong to a security.")
        trial.refused(insert, (marlowe, "2026-12-31", 0.0), "A close of zero", "A close is above zero.")
        trial.refused(insert, (marlowe, "2026-12-31", None), "A missing close", "A close is required.")
        trial.refused(insert, (marlowe, "2026-12-31", "n/a"), "A close of 'n/a'", "A close must be a number.")


@check(
    "tickers enforces the rules on periods, and allows a ticker to pass to another security",
    concept="sql.constraints",
    feedback="`PRIMARY KEY (ticker, valid_from)`, not `UNIQUE (ticker)`: MRL belonged to Marlowe and now "
    "belongs to Merrow. `CHECK (valid_to IS NULL OR valid_to > valid_from)`. And two partial unique "
    "indexes, `ON tickers (security_id) WHERE valid_to IS NULL` and `ON tickers (ticker) WHERE valid_to IS "
    "NULL`, for 'at most one in use'.",
)
def ticker_rules(s):
    with Trial(s) as trial:
        marlowe, merrow, kimber = (security(trial, name) for name in ("Marlowe Instruments", "Merrow Resources", "Kimber Paper"))
        aldermoor = security(trial, "Aldermoor Systems")
        insert = "INSERT INTO tickers (security_id, ticker, valid_from, valid_to) VALUES (?, ?, ?, ?)"
        trial.accepted(insert, (kimber, "KPR", "1990-01-02", "1998-02-23"), "An earlier, closed ticker for Kimber Paper")
        trial.accepted(insert, (merrow, "ALD", "1995-01-03", "2001-06-29"), "A closed period, long ago, in which Merrow traded as ALD")
        trial.refused(insert, (marlowe, "MWX", "2026-11-02", None), "A second ticker in use for Marlowe",
                      "A security has at most one ticker in use.")
        trial.refused(insert, (aldermoor, "MWI", "2026-11-02", None), "MWI in use for Aldermoor while Marlowe still uses it",
                      "A ticker is in use by at most one security.")
        trial.refused(insert, (aldermoor, "MRL", "2026-03-02", "2026-04-01"), "A second period for MRL starting on 2026-03-02",
                      "No two rows for the same ticker start on the same day.")
        trial.refused(insert, (kimber, "KPX", "1998-02-23", "1997-01-02"), "A period that ends before it begins",
                      "valid_to must be later than valid_from.")
        trial.refused(insert, (999, "ZZZ", "2020-01-02", None), "A ticker for security 999", "The security must exist.")
        trial.refused(insert, (kimber, None, "1990-01-02", "1991-01-02"), "A period with no ticker", "The ticker is required.")
        trial.refused(insert, (kimber, "KPQ", None, None), "A period with no valid_from", "valid_from is required.")


@check(
    "Who traded as MRL on a given day: the half-open periods answer correctly",
    concept="sql.point_in_time",
    feedback="A period runs from `valid_from` up to, but not including, `valid_to`. Marlowe's last day as "
    "MRL was 30 May 2025, so its period's `valid_to` is 31 May; on 31 May nobody traded as MRL, and from "
    "2 March 2026 Merrow does.",
)
def who_was_mrl(s):
    with Trial(s) as trial:
        for day, want in [
            ("2024-12-31", ["Marlowe Instruments"]),
            ("2025-05-30", ["Marlowe Instruments"]),
            ("2025-05-31", []),
            ("2025-08-29", []),
            ("2026-03-02", ["Merrow Resources"]),
        ]:
            got = owner_on(trial, "MRL", day)
            expect.true(got == want, f"On {day} the security trading as MRL should be {short(want)}; your tables say {short(got)}.")


@check(
    "The next ticker change costs two small edits, and the history stays whole",
    category="edge",
    concept="sql.security_master",
    feedback="A ticker change closes the period in use (`UPDATE tickers SET valid_to = ...`) and opens a new "
    "one; no price moves. If either step is refused, a rule is stricter than the specification.",
)
def next_change(s):
    with Trial(s) as trial:
        marlowe = security(trial, "Marlowe Instruments")
        trial.accepted("UPDATE tickers SET valid_to = '2026-11-02' WHERE ticker = 'MWI' AND valid_to IS NULL", (),
                       "Closing Marlowe's MWI period on 2026-11-02")
        trial.accepted("INSERT INTO tickers (security_id, ticker, valid_from, valid_to) VALUES (?, 'MWX', '2026-11-02', NULL)",
                       (marlowe,), "Opening an MWX period for Marlowe on 2026-11-02")
        trial.accepted("INSERT INTO prices (security_id, date, close) VALUES (?, '2026-11-30', 22.9)", (marlowe,),
                       "Marlowe's close on 2026-11-30")
        count = trial.rows("SELECT COUNT(*) FROM prices WHERE security_id = ?", (marlowe,))[0][0]
        expect.true(count == 54, f"After the change Marlowe has {count} closes; it should have 54, one history under three tickers.")
        expect.true(owner_on(trial, "MWX", "2026-11-30") == ["Marlowe Instruments"], "On 2026-11-30 MWX should be Marlowe's ticker.")


@check(
    "The legacy tables are exactly as they were",
    category="quality",
    concept="sql.security_master",
    feedback="Read the legacy tables; write only to the new ones. They are the record of what the old "
    "reports were built on.",
)
def evidence_untouched(s):
    for table, order in [("legacy_prices", "ticker, date"), ("legacy_securities", "ticker"), ("vendor_ticker_history", "company, first_day")]:
        before = s.query(f"SELECT * FROM {table} ORDER BY {order}", fresh=True).rows
        with Trial(s) as trial:
            after = trial.rows(f"SELECT * FROM {table} ORDER BY {order}")
        expect.true(after == before, f"`{table}` has been changed.")
