import gc
import shutil
import sqlite3
from pathlib import Path

from qcheck import CheckFailed, check, expect, short

FIRM = "firm.db"
COLUMNS = "transaction_id, account_id, date, type, ticker, quantity, price, amount, currency"

LOCKED = (
    "The check could not get at the target database because your function left a transaction open on "
    "it. Commit or roll back every transaction you begin (`with conn:` does both), and close the "
    "connection before returning, also when something fails."
)
ONE_TRANSACTION = (
    "The copied rows and the new high-water mark are one unit of work. Inside one `with conn:` block they "
    "are committed together or rolled back together; if the mark is committed on its own, before or "
    "after the rows, a failure between the two either skips rows forever or loads them twice."
)


# ---- helpers ------------------------------------------------------------------------------

def connect(path):
    gc.collect()
    return sqlite3.connect(path, timeout=0.5)


def query(path, sql, params=()):
    conn = connect(path)
    try:
        return conn.execute(sql, params).fetchall()
    except sqlite3.OperationalError as error:
        if "locked" in str(error):
            raise CheckFailed(LOCKED) from None
        if "no such table" in str(error):
            raise CheckFailed(
                f"The target database has no such table ({error}). Create `transactions` and `load_state` "
                "from the schema in the brief before loading."
            ) from None
        raise
    finally:
        conn.close()


def execute(path, *statements):
    conn = connect(path)
    try:
        for sql in statements:
            conn.execute(sql)
        conn.commit()
    except sqlite3.OperationalError as error:
        if "locked" in str(error):
            raise CheckFailed(LOCKED) from None
        raise
    finally:
        conn.close()


def source(name, through=None):
    """A copy of the order system's database, optionally as it stood at the close of `through`."""
    shutil.copyfile(FIRM, name)
    if through:
        execute(name, f"DELETE FROM transactions WHERE date > '{through}'")
    return name


def release(name, first, last):
    """Book into a source copy the firm's transactions dated first..last, as the next mornings would."""
    execute(
        name,
        f"ATTACH DATABASE '{FIRM}' AS original",
        f"INSERT INTO transactions SELECT * FROM original.transactions WHERE date BETWEEN '{first}' AND '{last}'",
    )


def target(name):
    for suffix in ["", "-journal"]:
        path = Path(name + suffix)
        if path.exists():
            path.unlink()
    return name


def rows_of(path, where="1 = 1"):
    return query(path, f"SELECT {COLUMNS} FROM transactions WHERE {where} ORDER BY transaction_id")


def mark(path):
    found = query(path, "SELECT high_water_mark FROM load_state WHERE feed = 'transactions'")
    return found[0][0] if found else None


def expect_copy(target_path, source_path, when, where="1 = 1"):
    want = rows_of(source_path, where)
    got = rows_of(target_path, where)
    if len(got) != len(want):
        raise CheckFailed(f"After {when}, the target holds {len(got)} transactions; the source holds {len(want)}.")
    if got != want:
        wrong = next(g for g, w in zip(got, want) if g != w)
        right = next(w for g, w in zip(got, want) if g != w)
        raise CheckFailed(f"After {when}, the target holds {short(wrong)} where the source holds {short(right)}.")


def increment(s, src, tgt):
    return s.call("load_increment", src, tgt)


def expect_failure(s, name, *args, what):
    try:
        s.fn(name)(*args)
    except Exception:  # noqa: BLE001 - any error is the right outcome
        return
    finally:
        gc.collect()
    raise CheckFailed(f"{what}, `{name}` returned normally. The error must reach the caller.")


# ---- checks ---------------------------------------------------------------------------------

@check(
    "The first load copies every transaction and records the largest id as the high-water mark",
    concept="sql.incremental_loads",
    feedback="With no row in `load_state` there is no mark, so everything is new. Copy the rows, then "
    "store the largest `transaction_id` you copied under `feed = 'transactions'`, and commit both.",
)
def first_morning(s):
    src = source("check_src_first.db", through="2026-10-23")
    tgt = target("check_tgt_first.db")
    count = increment(s, src, tgt)
    expect.equal(count, 6149, what="load_increment on an empty target (transactions to 23 October)")
    expect_copy(tgt, src, "the first load")
    expect.equal(mark(tgt), "T006149", what="the high-water mark after the first load")


@check(
    "The next morning copies only the four new transactions and moves the mark",
    concept="sql.incremental_loads",
    feedback="Ask the source only for rows whose `transaction_id` is above the mark "
    "(`WHERE transaction_id > ?`), then move the mark to the largest id copied.",
)
def next_morning(s):
    src = source("check_src_next.db", through="2026-10-23")
    tgt = target("check_tgt_next.db")
    increment(s, src, tgt)
    release(src, "2026-10-26", "2026-10-26")
    count = increment(s, src, tgt)
    expect.equal(count, 4, what="load_increment after the order system booked 26 October")
    expect_copy(tgt, src, "the second morning's load")
    expect.equal(mark(tgt), "T006153", what="the high-water mark after the second morning")


@check(
    "When nothing is new, the load copies nothing and leaves the mark alone",
    category="edge",
    concept="sql.incremental_loads",
    feedback="An increment with no new rows is a normal morning. Return 0, and do not move the mark: "
    "with no rows copied there is no new largest id, and a mark set to nothing (or reset) would make "
    "the next load copy the whole history again.",
)
def nothing_new(s):
    src = source("check_src_quiet.db", through="2026-10-26")
    tgt = target("check_tgt_quiet.db")
    increment(s, src, tgt)
    count = increment(s, src, tgt)
    expect.equal(count, 0, what="a second load_increment with nothing new")
    expect.equal(mark(tgt), "T006153", what="the high-water mark after a morning with nothing new")
    expect_copy(tgt, src, "a morning with nothing new")


@check(
    "An increment reads only what is above the mark, not the whole history",
    concept="sql.incremental_loads",
    feedback="An increment that copies every row and lets the upsert sort it out is a full reload in "
    "disguise: it reads the whole history every morning, which is the cost the mark exists to avoid. "
    "Rows below the mark are left alone; repairing them is what `backfill` is for.",
)
def reads_only_new(s):
    src = source("check_src_old.db", through="2026-10-23")
    tgt = target("check_tgt_old.db")
    increment(s, src, tgt)
    execute(src, "UPDATE transactions SET amount = amount + 1000 WHERE transaction_id = 'T006000'")
    release(src, "2026-10-26", "2026-10-26")
    count = increment(s, src, tgt)
    expect.equal(count, 4, what="load_increment after 26 October was booked")
    held = query(tgt, "SELECT amount FROM transactions WHERE transaction_id = 'T006000'")[0][0]
    original = query(FIRM, "SELECT amount FROM transactions WHERE transaction_id = 'T006000'")[0][0]
    expect.true(
        held == original,
        f"The source restated T006000 (an old transaction, below the mark) and the increment copied the "
        f"change: the target now holds amount {held!r}. An increment should not have read that row at all.",
    )


@check(
    "A transaction booked late for an earlier day is still picked up",
    category="edge",
    concept="sql.incremental_loads",
    feedback="The mark is the largest transaction id, not the latest date. A dividend booked on Tuesday "
    "for Friday carries Friday's date but Tuesday's id: a mark kept as a date would never see it, and the "
    "research copy would be short of that row for ever.",
)
def late_booking(s):
    src = source("check_src_late.db", through="2026-10-26")
    tgt = target("check_tgt_late.db")
    increment(s, src, tgt)
    execute(
        src,
        "INSERT INTO transactions VALUES "
        "('T006154', 'ACC0021', '2026-10-22', 'DIVIDEND', 'MSG', 23000, 2.15, 49450.0, 'ZAR')",
    )
    count = increment(s, src, tgt)
    expect.equal(count, 1, what="load_increment after a late booking dated 22 October")
    expect_copy(tgt, src, "the late booking was loaded")
    expect.equal(mark(tgt), "T006154", what="the high-water mark after the late booking")


@check(
    "backfill makes a range of days match the source: corrections applied, cancelled rows removed, nothing else touched",
    concept="sql.idempotent_batches",
    feedback="A backfill is a batch defined by its dates. Delete the target's rows in the range and insert "
    "the source's rows for the same range, in one transaction: that applies corrections and removes "
    "cancellations, and rows outside the range are never read or written. Leave the high-water mark alone.",
)
def backfill_corrections(s):
    src = source("check_src_fix.db")
    tgt = target("check_tgt_fix.db")
    increment(s, src, tgt)
    execute(
        src,
        "UPDATE transactions SET amount = -3600000.0, price = 65.4545 WHERE transaction_id = 'T006133'",
        "DELETE FROM transactions WHERE transaction_id = 'T006144'",
        "UPDATE transactions SET amount = amount - 500 WHERE transaction_id = 'T006100'",
    )
    count = s.call("backfill", src, tgt, "2026-10-19", "2026-10-23")
    expect.equal(count, 19, what='backfill(source, target, "2026-10-19", "2026-10-23")')
    expect_copy(tgt, src, "the backfill", where="date BETWEEN '2026-10-19' AND '2026-10-23'")
    outside = query(tgt, "SELECT amount FROM transactions WHERE transaction_id = 'T006100'")[0][0]
    original = query(FIRM, "SELECT amount FROM transactions WHERE transaction_id = 'T006100'")[0][0]
    expect.true(outside == original, "The backfill changed T006100, which is dated outside the range it was asked to repair.")
    expect.equal(mark(tgt), "T006166", what="the high-water mark after the backfill")


@check(
    "A backfill ahead of the mark, then the next increment: no duplicates and no error",
    category="edge",
    concept="sql.upserts",
    feedback="A backfill can bring in rows above the mark before the increment reaches them. The "
    "increment then meets rows that are already there: a plain INSERT fails on the primary key. "
    "Write with an upsert (`INSERT ... ON CONFLICT (transaction_id) DO UPDATE SET ...`) so that "
    "loading a row twice is harmless.",
)
def backfill_then_increment(s):
    src = source("check_src_ahead.db", through="2026-10-23")
    tgt = target("check_tgt_ahead.db")
    increment(s, src, tgt)
    release(src, "2026-10-26", "2026-10-30")
    count = s.call("backfill", src, tgt, "2026-10-26", "2026-10-27")
    expect.equal(count, 10, what='backfill(source, target, "2026-10-26", "2026-10-27")')
    expect.equal(mark(tgt), "T006149", what="the high-water mark after a backfill (it must not move)")
    count = increment(s, src, tgt)
    expect.equal(count, 17, what="the increment that followed the backfill")
    expect_copy(tgt, src, "a backfill followed by an increment")
    expect.equal(mark(tgt), "T006166", what="the high-water mark after the increment")


@check(
    "An increment that fails part of the way leaves the target and its mark as they were",
    category="edge",
    concept="sql.acid",
    feedback=ONE_TRANSACTION,
)
def atomic_increment(s):
    src = source("check_src_fail.db", through="2026-10-23")
    tgt = target("check_tgt_fail.db")
    increment(s, src, tgt)
    release(src, "2026-10-26", "2026-10-27")
    execute(
        tgt,
        "CREATE TRIGGER check_disk_full BEFORE INSERT ON transactions FOR EACH ROW "
        "WHEN NEW.transaction_id = 'T006155' "
        "BEGIN SELECT RAISE(ABORT, 'disk I/O error (simulated by the check)'); END",
    )
    expect_failure(s, "load_increment", src, tgt, what="When the target failed on T006155")
    expect.equal(query(tgt, "SELECT COUNT(*) FROM transactions")[0][0], 6149, what="the rows in the target after the failed increment")
    expect.equal(mark(tgt), "T006149", what="the high-water mark after the failed increment")
    execute(tgt, "DROP TRIGGER check_disk_full")
    count = increment(s, src, tgt)
    expect.equal(count, 10, what="the increment retried after the failure")
    expect_copy(tgt, src, "the retried increment")


@check(
    "Neither function writes to the order system's database",
    category="quality",
    concept="sql.etl_elt",
    feedback="The source is somebody else's system: read from it, write only to the target. Open it "
    "read-only (`sqlite3.connect(f\"file:{source_path}?mode=ro\", uri=True)`) and the database itself "
    "will refuse a write by mistake.",
)
def source_untouched(s):
    src = source("check_src_ro.db", through="2026-10-23")
    before = Path(src).read_bytes()
    tgt = target("check_tgt_ro.db")
    increment(s, src, tgt)
    s.call("backfill", src, tgt, "2026-10-01", "2026-10-23")
    increment(s, src, tgt)
    gc.collect()
    expect.true(Path(src).read_bytes() == before, "The source database file changed while your functions ran.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.incremental_loads",
    feedback="A hidden case starts from a source with no transactions at all, then books a few, then "
    "backfills a range in which the source has nothing, using `pathlib.Path` objects for the paths. "
    "With nothing copied there is no mark to record; an empty range in the source empties that range "
    "in the target; and a backfill that fails part of the way leaves the range as it was.",
)
def hidden_edges(s):
    src = source("check_src_hidden.db")
    execute(src, "DELETE FROM transactions")
    tgt = target("check_tgt_hidden.db")
    expect.equal(s.call("load_increment", Path(src), Path(tgt)), 0, what="an increment from an empty source")
    expect.equal(mark(tgt), None, what="the mark after an increment that copied nothing")
    release(src, "2026-10-26", "2026-10-27")
    expect.equal(s.call("load_increment", Path(src), Path(tgt)), 10, what="the first increment with rows")
    execute(src, "DELETE FROM transactions WHERE date = '2026-10-26'")
    expect.equal(s.call("backfill", Path(src), Path(tgt), "2026-10-26", "2026-10-26"), 0, what="a backfill of an emptied day")
    expect_copy(tgt, src, "the backfill of an emptied day")
    execute(
        tgt,
        "CREATE TRIGGER check_backfill_fail BEFORE INSERT ON transactions FOR EACH ROW "
        "WHEN NEW.transaction_id = 'T006158' "
        "BEGIN SELECT RAISE(ABORT, 'disk I/O error'); END",
    )
    before = rows_of(tgt)
    expect_failure(s, "backfill", src, tgt, "2026-10-27", "2026-10-27", what="When the target failed part of the way through a backfill")
    expect.true(rows_of(tgt) == before, "A failed backfill changed the target.")
    expect.equal(mark(tgt), "T006159", what="the mark")
