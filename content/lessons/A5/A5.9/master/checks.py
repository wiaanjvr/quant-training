import csv
import gc
import shutil
import sqlite3
from pathlib import Path

from qcheck import CheckFailed, check, expect, short

DAYS = ["2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30"]
REJECTED = {("2026-10-27", 87): "unknown ticker", ("2026-10-29", 609): "unknown account"}
LANDED = {"2026-10-26": 607, "2026-10-27": 608, "2026-10-28": 607, "2026-10-29": 608, "2026-10-30": 607}
TABLES = {
    "raw_positions": "batch_id, line_no",
    "rejects": "batch_id, line_no",
    "positions": "as_of, account_id, ticker",
    "load_log": "batch_id",
}

LOCKED = (
    "The check could not get at the database because your pipeline left a transaction open on it. "
    "Commit or roll back every transaction (`with conn:` does both), and close the connection before "
    "returning, also when a batch fails."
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
                f"The database has no such table ({error}). The pipeline should create its tables by "
                "running `pipeline_schema.sql` before it processes anything."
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


def source_path(day):
    """Pristine day files: the inbox's, except the 28th, which only the resend has complete."""
    return Path("resent" if day == "2026-10-28" else "inbox") / f"positions_{day}.csv"


def file_lines(day):
    with open(source_path(day), encoding="utf-8", newline="") as handle:
        return [line for line in csv.reader(handle) if line]


def write_lines(path, lines):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        csv.writer(handle, lineterminator="\n").writerows(lines)


def make_inbox(name, days=DAYS, cut_off=()):
    """A fresh inbox. A day in `cut_off` stops after 300 positions with no trailer, as the transfer did."""
    folder = Path(name)
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir()
    for day in days:
        lines = file_lines(day)
        if day in cut_off:
            lines = lines[:301]
        write_lines(folder / f"positions_{day}.csv", lines)
    return name


def database(name):
    for suffix in ["", "-journal"]:
        if Path(name + suffix).exists():
            Path(name + suffix).unlink()
    shutil.copyfile("firm.db", name)
    return name


def run(s, db, inbox, what=None):
    what = what or f'run_pipeline("{db}", "{inbox}")'
    result = s.call("run_pipeline", db, inbox)
    try:
        return [(str(batch), str(status)) for batch, status in result]
    except (TypeError, ValueError):
        raise CheckFailed(
            f"`{what}` should return a list of `(batch_id, status)` pairs, but it returned {short(result)}."
        ) from None


def expected_positions(day):
    lines = file_lines(day)
    rows = []
    for line_no, fields in enumerate(lines[1:], start=2):
        if fields[0] == "TRAILER" or (day, line_no) in REJECTED:
            continue
        account, ticker, quantity, value, currency = fields
        rows.append((day, account, ticker, int(quantity), round(float(value), 2), currency))
    return sorted(rows)


def held(db, day):
    found = query(
        db,
        "SELECT as_of, account_id, ticker, quantity, market_value, currency FROM positions WHERE as_of = ?",
        (day,),
    )
    return sorted((a, b, c, d, round(e, 2) if isinstance(e, (int, float)) else e, f) for a, b, c, d, e, f in found)


def expect_published(db, day, when):
    want, got = expected_positions(day), held(db, day)
    if len(got) != len(want):
        raise CheckFailed(f"After {when}, `positions` holds {len(got)} rows dated {day}; it should hold {len(want)}.")
    if got != want:
        wrong = next(row for row in got if row not in want)
        raise CheckFailed(f"After {when}, `positions` holds {short(wrong)}, which is not a valid line of the {day} file.")


def expect_absent(db, day, when):
    count = query(db, "SELECT COUNT(*) FROM positions WHERE as_of = ?", (day,))[0][0]
    expect.true(count == 0, f"After {when}, `positions` holds {count} rows dated {day}. It should hold none.")


def status_of(db, day):
    found = query(db, "SELECT status, message FROM load_log WHERE batch_id = ?", (day,))
    return found[0] if found else (None, None)


def dump(db):
    return {table: query(db, f"SELECT * FROM {table} ORDER BY {order}") for table, order in TABLES.items()}


ALL_PUBLISHED = [(day, "published") for day in DAYS]


# ---- checks ---------------------------------------------------------------------------------

@check(
    "A clean week: five batches published, each day's valid positions in `positions`",
    concept="sql.pipeline_stages",
    feedback="Process the files oldest first: land the lines, check the trailer, reject what the reference "
    "tables do not know, and publish the rest for that date. Return one `(batch_id, \"published\")` pair "
    "per batch, in the order processed.",
)
def clean_week(s):
    db = database("check_clean.db")
    result = run(s, db, make_inbox("check_inbox_clean"))
    expect.equal(result, ALL_PUBLISHED, what='run_pipeline("check_clean.db", "check_inbox_clean")')
    for day in DAYS:
        expect_published(db, day, "a clean week")


@check(
    "Every line lands as text; the two lines the reference data does not know are rejected with their reasons",
    concept="sql.etl_elt",
    feedback="Landing keeps the file as it arrived: one row per line after the header (the trailer is not "
    "a line of data), every field as the text in the file, so `1942668.00` stays `1942668.00`. Reading "
    "the file with pandas' default types turns that text into numbers before it is stored. Rejects come "
    "from the reference tables: an account not in `accounts`, or a ticker not in `securities`, found "
    "with an anti-join.",
)
def landing_and_rejects(s):
    db = database("check_land.db")
    run(s, db, make_inbox("check_inbox_land"))
    counts = dict(query(db, "SELECT batch_id, COUNT(*) FROM raw_positions GROUP BY batch_id"))
    expect.equal(counts, LANDED, what="the lines landed in raw_positions for each batch")
    line = query(
        db,
        "SELECT account_id, ticker, quantity, market_value, currency FROM raw_positions "
        "WHERE batch_id = '2026-10-27' AND line_no = 2",
    )
    expect.equal(line, [("ACC0001", "ASE", "109200", "1942668.00", "EUR")], what="line 2 of the 27th in raw_positions")
    found = query(db, "SELECT batch_id, line_no, reason FROM rejects ORDER BY batch_id, line_no")
    expect.equal(
        found,
        [("2026-10-27", 87, "unknown ticker"), ("2026-10-29", 609, "unknown account")],
        what="SELECT batch_id, line_no, reason FROM rejects",
    )


@check(
    "load_log records each batch as published, with rows landed, published and rejected that add up",
    concept="sql.pipeline_stages",
    feedback="One row per batch. For a published batch, `rows_landed` is the lines landed, "
    "`rows_published` the rows that reached `positions`, `rows_rejected` the rejects: the last two add up "
    "to the first, which is the pipeline's own control total.",
)
def load_log_counts(s):
    db = database("check_log.db")
    run(s, db, make_inbox("check_inbox_log"))
    found = query(
        db,
        "SELECT batch_id, source_file, status, rows_landed, rows_published, rows_rejected FROM load_log ORDER BY batch_id",
    )
    want = [
        (day, f"positions_{day}.csv", "published", LANDED[day], 607, LANDED[day] - 607) for day in DAYS
    ]
    expect.equal(found, want, what="load_log after a clean week")


@check(
    "A second run over the same inbox processes nothing and changes nothing",
    concept="sql.idempotent_batches",
    feedback="A batch that is already published is skipped, so a run that finds nothing new returns an "
    "empty list and leaves every table, the log's timestamps included, exactly as it was. Re-landing and "
    "re-publishing every file each morning would also give the same positions, but it is not an "
    "incremental pipeline, and the log would no longer say when each day was actually loaded.",
)
def second_run(s):
    db = database("check_twice.db")
    inbox = make_inbox("check_inbox_twice")
    run(s, db, inbox)
    before = dump(db)
    again = run(s, db, inbox)
    expect.equal(again, [], what="the second run_pipeline over the same inbox")
    after = dump(db)
    for table in TABLES:
        expect.true(before[table] == after[table], f"The second run changed `{table}`.")


@check(
    "The day that was cut off fails: earlier days published, nothing of it published, the run stopped there",
    concept="sql.pipeline_stages",
    feedback="The 28th stops after 300 positions with no trailer, and only the trailer can tell a short "
    "file from a quiet day. Record the batch as `failed` with a message in load_log, publish nothing "
    "for it, and stop: the reports compare each day with the one before, so a gap must halt the run, "
    "not be stepped over. Its lines stay landed, as evidence of what arrived.",
)
def cut_off_day(s):
    db = database("check_cut.db")
    result = run(s, db, make_inbox("check_inbox_cut", cut_off=["2026-10-28"]))
    expect.equal(
        result,
        [("2026-10-26", "published"), ("2026-10-27", "published"), ("2026-10-28", "failed")],
        what="run_pipeline on the inbox with the cut-off file",
    )
    for day in ["2026-10-28", "2026-10-29", "2026-10-30"]:
        expect_absent(db, day, "the run that met the cut-off file")
    status, message = status_of(db, "2026-10-28")
    expect.equal(status, "failed", what="the load_log status of the 28th")
    expect.true(message and str(message).strip(), "The failed batch's load_log row should carry a message saying what went wrong.")
    expect.equal(
        query(db, "SELECT COUNT(*) FROM raw_positions WHERE batch_id = '2026-10-28'")[0][0],
        300,
        what="the lines of the cut-off file landed in raw_positions",
    )
    expect.equal(
        query(db, "SELECT COUNT(*) FROM load_log WHERE batch_id IN ('2026-10-29', '2026-10-30')")[0][0],
        0,
        what="the load_log rows for the 29th and 30th after the run stopped",
    )


@check(
    "After the resend, the next run picks up from the failed day and leaves the published days alone",
    concept="sql.incremental_loads",
    feedback="The log is the pipeline's memory. A failed batch is retried, and everything after it follows; "
    "published batches are not touched again, so their log rows keep the time they were really loaded. "
    "A retried batch replaces what it landed last time instead of adding to it.",
)
def resume(s):
    db = database("check_resume.db")
    inbox = make_inbox("check_inbox_resume", cut_off=["2026-10-28"])
    run(s, db, inbox)
    before = query(db, "SELECT * FROM load_log WHERE batch_id IN ('2026-10-26', '2026-10-27') ORDER BY batch_id")
    shutil.copyfile(source_path("2026-10-28"), Path(inbox) / "positions_2026-10-28.csv")
    result = run(s, db, inbox)
    expect.equal(
        result,
        [("2026-10-28", "published"), ("2026-10-29", "published"), ("2026-10-30", "published")],
        what="run_pipeline after the custodian resent the 28th",
    )
    after = query(db, "SELECT * FROM load_log WHERE batch_id IN ('2026-10-26', '2026-10-27') ORDER BY batch_id")
    expect.true(before == after, "The run after the resend reprocessed the 26th or the 27th, which were already published.")
    for day in DAYS:
        expect_published(db, day, "the run after the resend")
    expect.equal(
        query(db, "SELECT COUNT(*) FROM raw_positions WHERE batch_id = '2026-10-28'")[0][0],
        607,
        what="the lines landed for the 28th after the resend",
    )


@check(
    "A failure while publishing a day rolls the day back, is logged, and is retried by the next run",
    category="edge",
    concept="sql.acid",
    feedback="Publishing a batch (its rejects, its positions and its `published` log row) is one "
    "transaction. When the database fails part of the way through, roll it back so that no half day "
    "reaches the reports, then record `failed` with the error in a transaction of its own, and stop. "
    "The next run must find the batch still unpublished and do it again.",
)
def fails_while_publishing(s):
    db = database("check_publish.db")
    inbox = make_inbox("check_inbox_publish")
    run(s, db, inbox)  # creates the tables
    execute(db, "DELETE FROM positions", "DELETE FROM rejects", "DELETE FROM raw_positions", "DELETE FROM load_log")
    execute(
        db,
        "CREATE TRIGGER check_disk_full BEFORE INSERT ON positions FOR EACH ROW "
        "WHEN NEW.as_of = '2026-10-29' AND NEW.account_id = 'ACC0036' AND NEW.ticker = 'RVD' "
        "BEGIN SELECT RAISE(ABORT, 'disk I/O error (simulated by the check)'); END",
    )
    result = run(s, db, inbox)
    expect.equal(
        result,
        [("2026-10-26", "published"), ("2026-10-27", "published"), ("2026-10-28", "published"), ("2026-10-29", "failed")],
        what="run_pipeline when the database failed while publishing the 29th",
    )
    expect_absent(db, "2026-10-29", "the failed publication of the 29th")
    expect_absent(db, "2026-10-30", "the run that stopped at the 29th")
    expect.equal(status_of(db, "2026-10-29")[0], "failed", what="the load_log status of the 29th")
    execute(db, "DROP TRIGGER check_disk_full")
    result = run(s, db, inbox)
    expect.equal(result, [("2026-10-29", "published"), ("2026-10-30", "published")], what="the run after the database recovered")
    for day in DAYS:
        expect_published(db, day, "the run after the database recovered")
    expect.equal(
        query(db, "SELECT COUNT(*) FROM rejects WHERE batch_id = '2026-10-29'")[0][0], 1, what="the rejects of the 29th"
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.pipeline_stages",
    feedback="A hidden case sends files whose trailer disagrees with the lines in them: a total quantity "
    "that does not match, and a line missing while the trailer still counts it. The trailer is the "
    "custodian's control total for the whole file: compare both its count and its total with what you "
    "landed, and fail the batch if either differs.",
)
def trailer_disagrees(s):
    for name, damage in [("total", "total"), ("count", "count")]:
        lines = file_lines("2026-10-27")
        if damage == "total":
            lines[-1] = ["TRAILER", lines[-1][1], str(int(lines[-1][2]) + 100)]
        else:
            del lines[40]
        inbox = make_inbox(f"check_inbox_trailer_{name}", days=["2026-10-26"])
        write_lines(Path(inbox) / "positions_2026-10-27.csv", lines)
        db = database(f"check_trailer_{name}.db")
        result = run(s, db, inbox, "run_pipeline(...)")
        expect.equal(result, [("2026-10-26", "published"), ("2026-10-27", "failed")], what="the batches processed")
        expect_absent(db, "2026-10-27", "a failed batch")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.acid",
    feedback="A hidden case makes the database refuse the `published` log row of a batch, and another "
    "passes `pathlib.Path` objects and an inbox that also holds a cover note and a half-transferred "
    "`.part` file, with the day files created out of date order. The positions of a batch and its "
    "`published` log row are committed together or not at all; only `positions_YYYY-MM-DD.csv` files "
    "are day files; and they are processed by date, not in the order the folder lists them.",
)
def log_and_inbox(s):
    db = database("check_hidden_log.db")
    inbox = make_inbox("check_inbox_hidden_log", days=["2026-10-26", "2026-10-27"])
    run(s, db, inbox)
    execute(db, "DELETE FROM positions", "DELETE FROM rejects", "DELETE FROM raw_positions", "DELETE FROM load_log")
    for event in ["INSERT", "UPDATE"]:
        execute(
            db,
            f"CREATE TRIGGER check_log_{event.lower()} BEFORE {event} ON load_log FOR EACH ROW "
            "WHEN NEW.batch_id = '2026-10-27' AND NEW.status = 'published' "
            "BEGIN SELECT RAISE(ABORT, 'disk I/O error'); END",
        )
    result = run(s, db, inbox, "run_pipeline(...)")
    expect.equal(result, [("2026-10-26", "published"), ("2026-10-27", "failed")], what="the batches processed")
    expect_absent(db, "2026-10-27", "a batch whose published log row could not be written")

    folder = Path("check_inbox_noise")
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir()
    for day in ["2026-10-30", "2026-10-27", "2026-10-26"]:
        write_lines(folder / f"positions_{day}.csv", file_lines(day))
    (folder / "cover_note.txt").write_text("Positions attached. Regards, the custodian\n", encoding="utf-8")
    (folder / "positions_2026-10-31.csv.part").write_text("account_id,ticker\nACC0001,AS", encoding="utf-8")
    db = Path(database("check_hidden_noise.db"))
    result = run(s, db, folder, "run_pipeline(...)")
    expect.equal(
        result,
        [("2026-10-26", "published"), ("2026-10-27", "published"), ("2026-10-30", "published")],
        what="the batches processed",
    )
