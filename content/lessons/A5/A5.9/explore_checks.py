import gc
import sqlite3
from pathlib import Path

from qcheck import check, expect


def book(s):
    value = s.var("book")
    try:
        return {row[0]: row[1] for row in value}
    except (TypeError, IndexError):
        expect.true(False, "`book` should still be what `report` returns")


def count(db, day):
    gc.collect()
    conn = sqlite3.connect(db, timeout=0.5)
    try:
        return conn.execute("SELECT COUNT(*) FROM positions WHERE as_of = ?", (day,)).fetchone()[0]
    finally:
        conn.close()


@check("the same file loaded twice by the appending loader")
def e1(s):
    expect.true(book(s).get("2026-10-27") == 1214, "load the 27th twice with `load_appending`, then report")


@check("the job died part of the way through the 28th")
def e2(s):
    expect.true(
        book(s).get("2026-10-28") == 300,
        "call `load_appending` on the 28th with `crash_after=300` inside try/except, then report",
    )


@check("load_batch replaces its day, also when it dies part way")
def e3(s):
    load_batch = s.fn("load_batch")
    db = "explore_check_e3.db"
    if Path(db).exists():
        Path(db).unlink()
    load_batch(db, "positions_2026-10-27.csv")
    load_batch(db, "positions_2026-10-27.csv")
    expect.true(count(db, "2026-10-27") == 607, "loading the 27th twice with `load_batch` should leave 607 rows")
    try:
        load_batch(db, "positions_2026-10-28.csv", crash_after=300)
    except Exception:  # noqa: BLE001
        pass
    load_batch(db, "positions_2026-10-28.csv", crash_after=None)
    expect.true(count(db, "2026-10-28") == 607, "after a crash and a re-run, the 28th should hold 607 rows")
    try:
        load_batch(db, "positions_2026-10-28.csv", crash_after=300)
    except Exception:  # noqa: BLE001
        pass
    expect.true(
        count(db, "2026-10-28") == 607,
        "a load of the 28th that dies part way should leave the earlier load of the 28th intact",
    )
