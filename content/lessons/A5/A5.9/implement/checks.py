import csv
import gc
import sqlite3
from datetime import datetime
from pathlib import Path

from qcheck import CheckFailed, check, expect, short

DAY27 = "exports/positions_2026-10-27.csv"
DAY28 = "exports/positions_2026-10-28.csv"
DAMAGED = "exports/positions_2026-10-29.csv"
RESENT = "resent/positions_2026-10-29.csv"

LOCKED = (
    "The check could not get at the database because your function left a transaction open on it. "
    "Commit or roll back every transaction you begin (`with conn:` does both), and close the connection "
    "before returning, also when something fails."
)
ONE_TRANSACTION = (
    "The delete, the inserts and the load_log row belong in one transaction: `with conn:` around all "
    "three commits them together when the block ends and rolls all of them back if anything inside "
    "raises. A `commit()` between them, or a library call that commits by itself (pandas' `to_sql` "
    "does), ends the transaction early, and a failure after that point leaves half a load behind."
)


# ---- helpers: the check's own connections, separate from the player's -------------------------

def connect(path):
    gc.collect()  # let go of any connection a failed call left behind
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
                f"The database has no such table ({error}). `load_positions` should create both tables "
                "with `SCHEMA` before loading."
            ) from None
        raise
    finally:
        conn.close()


def execute(path, sql):
    conn = connect(path)
    try:
        conn.execute(sql)
        conn.commit()
    except sqlite3.OperationalError as error:
        if "locked" in str(error):
            raise CheckFailed(LOCKED) from None
        if "no such table" in str(error):
            raise CheckFailed(
                f"The database has no such table ({error}). `load_positions` should create both tables "
                "with `SCHEMA` before loading."
            ) from None
        raise
    finally:
        conn.close()


def fresh(name):
    path = Path(name)
    if path.exists():
        path.unlink()
    return name


def file_rows(path):
    """The rows of an export as the check expects to find them in the table."""
    with open(path, encoding="utf-8", newline="") as handle:
        return sorted(
            (r["as_of"], r["account_id"], r["ticker"], int(r["quantity"]), round(float(r["market_value"]), 2), r["currency"])
            for r in csv.DictReader(handle)
        )


def table_rows(db, as_of):
    found = query(
        db,
        "SELECT as_of, account_id, ticker, quantity, market_value, currency FROM positions WHERE as_of = ?",
        (as_of,),
    )
    return sorted((a, b, c, d, round(e, 2) if isinstance(e, float) else e, f) for a, b, c, d, e, f in found)


def expect_day(db, as_of, path, when):
    want = file_rows(path)
    got = table_rows(db, as_of)
    if len(got) != len(want):
        raise CheckFailed(
            f"After {when}, `positions` holds {len(got)} rows dated {as_of}; the file has {len(want)}."
        )
    if got != want:
        wrong = next(row for row in got if row not in want)
        raise CheckFailed(
            f"After {when}, the rows dated {as_of} do not match the file. For example, the table holds "
            f"{short(wrong)}, which is not a row of `{path}`."
        )


def load(s, db, path):
    return s.call("load_positions", db, path)


def write_export(name, rows):
    with open(name, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["as_of", "account_id", "ticker", "quantity", "market_value", "currency"])
        writer.writerows(rows)
    return name


def corrected_28th(name):
    """The custodian's correction to the 28th: one quantity changed, one closed position gone."""
    with open(DAY28, encoding="utf-8", newline="") as handle:
        rows = [list(r.values()) for r in csv.DictReader(handle)]
    rows[0][3] = "110000"  # ACC0001 ASE
    rows[0][4] = f"{110000 * 17.86:.2f}"
    del rows[3]  # ACC0001 FNM, sold the evening before
    return write_export(name, rows)


FAIL = "BEGIN SELECT RAISE(ABORT, 'disk I/O error (simulated by the check)'); END"


def fail_on_position(db):
    """Make the database refuse one row half-way through the 28th (ACC0036 comes after ACC0001)."""
    execute(
        db,
        "CREATE TRIGGER check_disk_full BEFORE INSERT ON positions FOR EACH ROW "
        f"WHEN NEW.as_of = '2026-10-28' AND NEW.account_id = 'ACC0036' AND NEW.ticker = 'RVD' {FAIL}",
    )


def fail_on_log(db):
    """Make the database refuse any write of the 28th's load_log row."""
    for event in ["INSERT", "UPDATE"]:
        execute(
            db,
            f"CREATE TRIGGER check_log_{event.lower()} BEFORE {event} ON load_log FOR EACH ROW "
            f"WHEN NEW.batch_id = '2026-10-28' {FAIL}",
        )


def expect_failure(s, db, path, what):
    try:
        s.fn("load_positions")(db, path)
    except Exception:  # noqa: BLE001 - any error is the right outcome here
        return
    finally:
        gc.collect()
    raise CheckFailed(
        f"{what}, `load_positions` returned normally. The error must reach the caller, so that the job "
        "is seen to have failed."
    )


# ---- checks ---------------------------------------------------------------------------------

@check(
    "Loading the export for the 27th puts its 607 rows in `positions` and returns 607",
    concept="sql.idempotent_batches",
    feedback="Convert each row as you read it (`int` for quantity, `float` for market value), insert "
    "them, and commit: a check reads the database through a connection of its own, which sees only "
    "what has been committed.",
)
def first_load(s):
    db = fresh("check_first.db")
    count = load(s, db, DAY27)
    expect.equal(count, 607, what=f'load_positions("check_first.db", "{DAY27}")')
    expect_day(db, "2026-10-27", DAY27, "one load of the 27th")


@check(
    "Loading the same file twice leaves one copy, not two",
    concept="sql.idempotent_batches",
    feedback="This is Dev's doubled book. An append cannot be run twice safely. Make the load replace "
    "its batch: delete the rows dated `as_of` and insert the file's rows, so that the second run "
    "starts from where the first one did.",
)
def run_twice(s):
    db = fresh("check_twice.db")
    load(s, db, DAY27)
    count = load(s, db, DAY27)
    expect.equal(count, 607, what="the second load_positions of the 27th")
    expect_day(db, "2026-10-27", DAY27, "loading the 27th twice")


@check(
    "Reloading the 27th leaves the 28th exactly as it was",
    category="edge",
    concept="sql.idempotent_batches",
    feedback="A batch is one day. `DELETE FROM positions` without a `WHERE` clause, or with the wrong "
    "one, removes other days' rows as well; reloading Monday must never cost you Tuesday.",
)
def other_days_survive(s):
    db = fresh("check_days.db")
    load(s, db, DAY27)
    load(s, db, DAY28)
    load(s, db, DAY27)
    expect_day(db, "2026-10-28", DAY28, "loading the 27th, the 28th, then the 27th again")
    expect_day(db, "2026-10-27", DAY27, "loading the 27th, the 28th, then the 27th again")


@check(
    "A corrected file replaces the day: a changed quantity is updated and a closed position disappears",
    category="edge",
    concept="sql.idempotent_batches",
    feedback="A positions file is a snapshot: whatever is not in it is not held. An upsert updates the "
    "rows that are in the new file but leaves behind a position that has since been sold. Deleting the "
    "batch before inserting it removes those too.",
)
def correction_replaces(s):
    db = fresh("check_correction.db")
    load(s, db, DAY28)
    path = corrected_28th("check_corrected_2026-10-28.csv")
    count = load(s, db, path)
    expect.equal(count, 606, what="load_positions of the corrected 28th")
    expect_day(db, "2026-10-28", path, "loading the custodian's correction to the 28th")


@check(
    "load_log holds one row per batch: its date, the file's name and the rows loaded",
    concept="sql.upserts",
    feedback="One row per batch, keyed by `batch_id`, which is the `as_of` date. A second load of the same "
    "batch updates that row: `INSERT ... ON CONFLICT (batch_id) DO UPDATE SET ...`. `source_file` is the "
    "file's name without its folder (`Path(csv_path).name`), and `loaded_at` the time as ISO text.",
)
def load_log(s):
    db = fresh("check_log.db")
    load(s, db, DAY27)
    load(s, db, DAY28)
    load(s, db, DAY27)
    found = query(db, "SELECT batch_id, source_file, rows_loaded FROM load_log ORDER BY batch_id")
    expect.equal(
        found,
        [("2026-10-27", "positions_2026-10-27.csv", 607), ("2026-10-28", "positions_2026-10-28.csv", 607)],
        what="SELECT batch_id, source_file, rows_loaded FROM load_log after loading the 27th, the 28th and the 27th again",
    )
    for (stamp,) in query(db, "SELECT loaded_at FROM load_log"):
        try:
            datetime.fromisoformat(str(stamp))
        except ValueError:
            raise CheckFailed(
                f"`loaded_at` holds {stamp!r}, which is not an ISO date and time. "
                "`datetime.now(timezone.utc).isoformat()` gives one."
            ) from None


@check(
    "The damaged file for the 29th raises ValueError and changes nothing; the resent file then loads",
    concept="sql.acid",
    feedback="Line 304 has a quantity of `#VALUE!`. SQLite would store that text in an INTEGER column "
    "without complaint, so the conversion in Python is what stops it: `int()` raises ValueError. "
    "Either convert every row before writing anything, or write inside one transaction that the error "
    "rolls back. Either way, nothing from the damaged file may be committed.",
)
def damaged_file(s):
    db = fresh("check_damaged.db")
    load(s, db, DAY27)
    load(s, db, DAY28)
    try:
        s.fn("load_positions")(db, DAMAGED)
    except ValueError:
        pass
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(
            f'`load_positions("check_damaged.db", "{DAMAGED}")` raised {type(error).__name__}: {error}. '
            "A row that cannot be converted should raise ValueError, naming its line."
        ) from None
    else:
        raise CheckFailed(
            f'`load_positions("check_damaged.db", "{DAMAGED}")` returned normally. Line 304 holds a '
            "quantity of `#VALUE!`: the file is damaged and should be refused with ValueError."
        )
    finally:
        gc.collect()
    left = query(db, "SELECT COUNT(*) FROM positions WHERE as_of = '2026-10-29'")[0][0]
    expect.true(left == 0, f"After the damaged file was refused, `positions` holds {left} rows dated 2026-10-29. It should hold none.")
    logged = query(db, "SELECT COUNT(*) FROM load_log WHERE batch_id = '2026-10-29'")[0][0]
    expect.true(logged == 0, "After the damaged file was refused, load_log has a row for 2026-10-29. Nothing was loaded.")
    expect_day(db, "2026-10-28", DAY28, "the damaged file was refused")
    load(s, db, RESENT)
    expect_day(db, "2026-10-29", RESENT, "loading the resent file")


@check(
    "A failure half-way through writing leaves the earlier load of that day exactly as it was",
    category="edge",
    concept="sql.acid",
    feedback=ONE_TRANSACTION,
)
def fails_while_writing(s):
    db = fresh("check_halfway.db")
    load(s, db, DAY28)
    expect_day(db, "2026-10-28", DAY28, "the first load of the 28th")
    path = corrected_28th("check_halfway_2026-10-28.csv")
    fail_on_position(db)
    expect_failure(s, db, path, "When the database failed on the row for ACC0036 RVD")
    try:
        expect_day(db, "2026-10-28", DAY28, "a load of the correction that failed half-way through writing")
    except CheckFailed as failure:
        raise CheckFailed(
            f"{failure} The earlier, complete load of the 28th should still be there: the delete and the "
            "inserts that ran before the failure must be rolled back together."
        ) from None
    logged = query(db, "SELECT rows_loaded FROM load_log WHERE batch_id = '2026-10-28'")
    expect.equal(logged, [(607,)], what="the rows_loaded logged for the 28th after the failed load")
    execute(db, "DROP TRIGGER check_disk_full")
    load(s, db, path)
    expect_day(db, "2026-10-28", path, "the same correction was loaded again once the database had recovered")


@check(
    "A failure while writing the log leaves the day's rows as they were",
    category="edge",
    concept="sql.acid",
    feedback=ONE_TRANSACTION,
)
def log_in_same_transaction(s):
    db = fresh("check_logfail.db")
    load(s, db, DAY28)
    expect_day(db, "2026-10-28", DAY28, "the first load of the 28th")
    path = corrected_28th("check_logfail_2026-10-28.csv")
    fail_on_log(db)
    expect_failure(s, db, path, "When the database refused the load_log row for the 28th")
    try:
        expect_day(db, "2026-10-28", DAY28, "a load whose log row could not be written")
    except CheckFailed as failure:
        raise CheckFailed(
            f"{failure} The rows were committed although their log row was not: a log that disagrees "
            "with the table is worse than none."
        ) from None


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.idempotent_batches",
    feedback="A hidden case passes the paths as `pathlib.Path` objects, to a database file that does not "
    "exist yet, loads several days in an unusual order and reloads some of them, and then checks that "
    "your function left no transaction open and every value was stored as a number. Create the tables "
    "if they are missing, close the connection in every case, and convert quantities with `int()`.",
)
def hidden_paths_and_order(s):
    db = Path(fresh("check_hidden.db"))
    opened = []
    real_connect = sqlite3.connect

    def tracking_connect(*args, **kwargs):
        conn = real_connect(*args, **kwargs)
        opened.append(conn)
        return conn

    sqlite3.connect = tracking_connect
    try:
        for path in [RESENT, DAY28, DAY27, RESENT, DAY28]:
            s.call("load_positions", db, Path(path))
    finally:
        sqlite3.connect = real_connect
    for conn in opened:
        try:
            conn.execute("SELECT 1")
        except sqlite3.ProgrammingError:
            continue  # closed, as it should be
        conn.close()
        raise CheckFailed("`load_positions` returned with its connection still open.")
    opened.clear()
    expect_day(str(db), "2026-10-27", DAY27, "several loads")
    expect_day(str(db), "2026-10-28", DAY28, "several loads")
    expect_day(str(db), "2026-10-29", RESENT, "several loads")
    types = query(str(db), "SELECT DISTINCT typeof(quantity), typeof(market_value) FROM positions")
    expect.equal(types, [("integer", "real")], what="the storage types of quantity and market_value")
    expect.equal(query(str(db), "SELECT COUNT(*) FROM load_log")[0][0], 3, what="the rows in load_log")
    conn = connect(str(db))
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.rollback()
    except sqlite3.OperationalError:
        raise CheckFailed(LOCKED) from None
    finally:
        conn.close()
