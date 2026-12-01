import gc
import sqlite3
from pathlib import Path

from qcheck import CheckFailed, check, expect

DAY29 = {"EUR": 1.071513, "GBP": 1.23202, "ZAR": 0.056931}
DAY30 = {"EUR": 1.067683, "GBP": 1.230671, "ZAR": 0.057047}


def fresh(name):
    if Path(name).exists():
        Path(name).unlink()
    return name


def stored(db, day):
    gc.collect()
    conn = sqlite3.connect(db, timeout=0.5)
    try:
        rows = conn.execute("SELECT currency, usd_per_unit FROM fixings WHERE day = ? ORDER BY currency", (day,)).fetchall()
    except sqlite3.OperationalError as error:
        raise CheckFailed(
            f"Reading the fixings failed ({error}). Commit what you store and close the connection, "
            "also when something goes wrong."
        ) from None
    finally:
        conn.close()
    return rows


def expect_day(db, day, rates, when):
    expect.equal(stored(db, day), sorted(rates.items()), what=f"the fixings stored for {day} after {when}")


@check(
    "Storing a day twice leaves one set of fixings, and the other day is untouched",
    concept="sql.idempotent_batches",
    feedback="The day is the batch. Delete that day's fixings and insert the new ones, so a second run "
    "replaces the first instead of adding to it; a `WHERE day = ?` keeps every other day out of it.",
)
def twice(s):
    db = fresh("check_twice.db")
    expect.equal(s.call("store_fixings", db, "2026-10-29", DAY29), 3, what='store_fixings(db, "2026-10-29", rates)')
    s.call("store_fixings", db, "2026-10-30", DAY30)
    s.call("store_fixings", db, "2026-10-30", DAY30)
    expect_day(db, "2026-10-30", DAY30, "storing the 30th twice")
    expect_day(db, "2026-10-29", DAY29, "storing the 30th twice")


@check(
    "A corrected set replaces the day, including a currency the vendor withdrew",
    category="edge",
    concept="sql.idempotent_batches",
    feedback="A day's fixings are a snapshot: a currency missing from the corrected set should not "
    "survive from the first one. Replace the whole day rather than updating the rates you were given.",
)
def correction(s):
    db = fresh("check_fix.db")
    s.call("store_fixings", db, "2026-10-30", DAY30)
    corrected = {"EUR": 1.0677, "GBP": 1.230671}
    s.call("store_fixings", db, "2026-10-30", corrected)
    expect_day(db, "2026-10-30", corrected, "a corrected set without ZAR")


@check(
    "A bad rate raises ValueError and leaves the day's earlier fixings as they were",
    concept="sql.acid",
    feedback="Check every rate before writing anything, or write inside one transaction (`with conn:`) "
    "that the error rolls back. A rate of zero, a negative rate or text such as 'n/a' is not a rate, and "
    "SQLite would store any of them without complaint.",
)
def bad_rate(s):
    db = fresh("check_bad.db")
    s.call("store_fixings", db, "2026-10-30", DAY30)
    for bad in [0.0, -1.2, "n/a"]:
        expect.raises(ValueError, s.fn("store_fixings"), db, "2026-10-30", {"EUR": 1.0677, "ZAR": bad})
        gc.collect()
        expect_day(db, "2026-10-30", DAY30, f"a refused set with a ZAR rate of {bad!r}")


@check(
    "A failure part of the way through writing leaves the day's earlier fixings intact",
    category="edge",
    concept="sql.acid",
    feedback="The delete and the inserts are one transaction: inside `with conn:` they commit together, "
    "and an error rolls both back. Committing after each statement leaves the day half empty when the "
    "database fails.",
)
def fails_while_writing(s):
    db = fresh("check_fail.db")
    s.call("store_fixings", db, "2026-10-30", DAY30)
    gc.collect()
    conn = sqlite3.connect(db, timeout=0.5)
    conn.execute(
        "CREATE TRIGGER check_fail BEFORE INSERT ON fixings FOR EACH ROW WHEN NEW.currency = 'ZAR' "
        "BEGIN SELECT RAISE(ABORT, 'disk I/O error (simulated by the check)'); END"
    )
    conn.commit()
    conn.close()
    try:
        s.fn("store_fixings")(db, "2026-10-30", {"EUR": 1.0677, "GBP": 1.2307, "ZAR": 0.05705})
    except Exception:  # noqa: BLE001
        pass
    else:
        raise CheckFailed("When the database failed on the ZAR fixing, `store_fixings` returned normally.")
    expect_day(db, "2026-10-30", DAY30, "a store that failed on its last fixing")
