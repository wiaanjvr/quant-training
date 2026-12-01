import contextlib
import shutil
import sqlite3

from qcheck import CheckFailed, check, expect

FILE = [
    ("2026-10-30", "EUR", 1.067683), ("2026-10-30", "GBP", 1.230671), ("2026-10-30", "ZAR", 0.057147),
    ("2026-11-02", "EUR", 1.069214), ("2026-11-02", "GBP", 1.232905), ("2026-11-02", "ZAR", 0.057382),
]
OPEN = ("Your script ends with a transaction still open, holding a lock: nothing since BEGIN is "
        "committed, and no other connection can even read the table.")
RECENT = "SELECT date, currency, usd_per_unit FROM fx_rates WHERE date >= '2026-10-30' ORDER BY date, currency"
OLDER = "SELECT date, currency, usd_per_unit FROM fx_rates WHERE date < '2026-10-30' ORDER BY date, currency"


def committed(s, sql):
    """Rows as a second connection sees them: only what the player's script committed."""
    if not s.in_transaction:
        return s.query(sql, committed=True).rows
    # A transaction left open may hold a lock: read with a short wait rather than the default five seconds.
    try:
        with contextlib.closing(sqlite3.connect(s.database_path, timeout=0.2)) as reader:
            return reader.execute(sql).fetchall()
    except sqlite3.OperationalError:
        raise CheckFailed(OPEN) from None


@check("Every fixing in the file is in fx_rates at the file's value", concept="sql.upserts",
       feedback="Friday's rows exist already and must be updated; Monday's are new and must be inserted.")
def loaded(s):
    expect.equal(committed(s, RECENT), FILE, what="the committed fixings from 2026-10-30 onwards")


@check("Running the script a second time neither fails nor changes anything", concept="sql.upserts",
       feedback="A plain INSERT fails on rows that exist. An upsert sets each fixing to the file's value, "
       "which is the same on every run.")
def runs_twice(s):
    shutil.copyfile(s.reference_path, "twice.db")
    tables = []
    for _ in range(2):
        connection = sqlite3.connect("twice.db", isolation_level=None, timeout=0.5)
        try:
            for text in s.statements:
                try:
                    connection.execute(text).fetchall()
                except sqlite3.Error as error:
                    raise CheckFailed(f"Run {len(tables) + 1} of your script stopped at "
                                      f"`{text.splitlines()[0][:60]}`: {error}.") from None
        finally:
            connection.close()
        with contextlib.closing(sqlite3.connect("twice.db")) as reader:
            tables.append(reader.execute("SELECT * FROM fx_rates ORDER BY date, currency").fetchall())
    expect.true(tables[0] == tables[1], "The second run changed fx_rates.")


@check("No other date's fixings change", category="edge", concept="sql.upserts",
       feedback="Only the six rows in the file are the vendor's to change.")
def others_untouched(s):
    expect.true(committed(s, OLDER) == s.query(OLDER, fresh=True).rows, "Fixings before 30 October changed.")


@check("The script ends with the six fixings, ordered by date and currency", concept="sql.upserts",
       feedback="SELECT date, currency, usd_per_unit FROM fx_rates for 30 October onwards, ORDER BY date, currency.")
def final_rows(s):
    s.expect_result(rows=FILE, columns=["date", "currency", "usd_per_unit"], ordered=True, tol=1e-9)
