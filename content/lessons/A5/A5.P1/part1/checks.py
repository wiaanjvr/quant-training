import csv
import re
import shutil
import sqlite3
from pathlib import Path

from qcheck import CheckFailed, check, expect, short

WEEK = ["2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30"]
TABLES = ["load_log", "stg_securities", "stg_prices", "stg_positions"]
FILES = {"securities.csv": "stg_securities", "prices.csv": "stg_prices", "positions.csv": "stg_positions"}
POWER_CUT = "disk I/O error (simulated by the check)"

SCHEMA_HINT = (
    "The checks read the tables exactly as `research_schema.sql` defines them. Run that file on every "
    "connection (`conn.executescript(...)`) and write into its tables and columns."
)


# ---- helpers ---------------------------------------------------------------------------------


def make_inbox(name, days=WEEK, resend=False):
    """A private copy of some of the week's day folders, so that nothing a check does touches inbox/."""
    folder = Path(name)
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
    for day in days:
        source = Path("redelivery") / day if (resend and day == "2026-10-29") else Path("inbox") / day
        shutil.copytree(source, folder / day)
    return name


def fresh_db(name, schema=False):
    path = Path(name)
    path.unlink(missing_ok=True)
    if schema:  # the checks' triggers need the tables before the player's code first runs
        conn = sqlite3.connect(name)
        conn.executescript(Path("research_schema.sql").read_text(encoding="utf-8"))
        conn.close()
    return name


def query(db, sql, params=()):
    conn = sqlite3.connect(db)
    try:
        return conn.execute(sql, params).fetchall()
    except sqlite3.Error as error:
        raise CheckFailed(f"Reading the database failed: {error}. {SCHEMA_HINT}") from None
    finally:
        conn.close()


def execute(db, sql):
    conn = sqlite3.connect(db, isolation_level=None)
    try:
        conn.execute(sql)
    finally:
        conn.close()


def dump(db):
    """Every row of every table, in a fixed order: two databases are the same when their dumps are."""
    return {table: sorted(query(db, f"SELECT * FROM {table}"), key=repr) for table in TABLES}


def land(s, db, inbox):
    result = s.call("land", db, inbox)
    expect.true(
        isinstance(result, list) and all(isinstance(item, str) for item in result),
        f"`land({db!r}, {inbox!r})` should return a list of batch ids such as '2026-10-26/1', but it "
        f"returned {short(result)}.",
    )
    return result


def land_raises(s, db, inbox, what):
    """Call land, which must raise. Returns the exception."""
    try:
        result = s.fn("land")(db, inbox)
    except CheckFailed:
        raise
    except Exception as error:  # noqa: BLE001 - any error is the right outcome here
        return error
    raise CheckFailed(f"{what} `land` should have raised, but it returned {short(result)}.")


def log(db):
    return {
        row[0]: row[1:]
        for row in query(db, "SELECT batch_id, business_date, delivery, status, rows_staged, message FROM load_log")
    }


def staged_count(db, batch_id):
    return {
        table: query(db, f"SELECT COUNT(*) FROM {table} WHERE batch_id = ?", (batch_id,))[0][0]
        for table in FILES.values()
    }


def reference_rows(folder, batch_id):
    """The staging rows a correct land would write for one day folder, read with the csv module."""
    expected = {}
    for name, table in FILES.items():
        rows = []
        with open(Path(folder) / name, newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            for record in reader:
                line = reader.line_num
                if name == "securities.csv":
                    values = (record["security_id"].strip(), record["ticker"].strip().upper(),
                              record["name"].strip(), record["currency"].strip().upper())
                elif name == "prices.csv":
                    values = (record["price_date"].strip(), record["ticker"].strip().upper(), float(record["close"]))
                else:
                    values = (record["account_id"].strip().upper(), record["ticker"].strip().upper(),
                              int(record["quantity"].replace(",", "")))
                rows.append((batch_id, line, *values))
        expected[table] = sorted(rows)
    return expected


def rewrite(path, change):
    """Apply `change` to the text of a delivered file in a check's own inbox copy."""
    path = Path(path)
    path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")


# ---- checks ----------------------------------------------------------------------------------


@check(
    "land stages the week as five batches and logs each one",
    concept="sql.pipeline_stages",
    feedback="One batch per delivery: its id is the folder's date and the manifest's delivery number, "
    "'2026-10-26/1'. Its load_log row says `staged`, counts the rows of all three files together, keeps "
    "the manifest's text exactly as it arrived, and has no message.",
)
def stages_the_week(s):
    db, inbox = fresh_db("chk_week.db"), make_inbox("chk_week")
    result = land(s, db, inbox)
    expect.equal(result, [f"{day}/1" for day in WEEK], what=f"land({db!r}, {inbox!r})")
    expected = {
        f"{day}/1": (day, 1, "staged", 729 if day == "2026-10-29" else 727, None) for day in WEEK
    }
    actual = log(db)
    expect.equal(sorted(actual), sorted(expected), what="the batch ids in load_log")
    for batch_id, row in expected.items():
        expect.equal(
            actual[batch_id], row,
            what=f"(business_date, delivery, status, rows_staged, message) in load_log for {batch_id}",
        )
    text = (Path(inbox) / "2026-10-28" / "manifest.json").read_text(encoding="utf-8")
    stored = query(db, "SELECT manifest FROM load_log WHERE batch_id = '2026-10-28/1'")[0][0]
    expect.true(
        stored == text,
        f"load_log.manifest for 2026-10-28/1 should be the manifest's text exactly as delivered, but it is "
        f"{short(stored)}.",
    )


@check(
    "Every data line of the three files is staged once, with its batch and line number",
    concept="ds.pandas_io",
    feedback="Each staging row is one line of one file: the batch id, the line's number in the file "
    "(the header is line 1, so the first data row is line 2), and the file's values. A row missing, "
    "staged twice or numbered from 0 or 1 breaks the address that lineage will rely on in part 3.",
)
def every_line(s):
    db, inbox = fresh_db("chk_lines.db"), make_inbox("chk_lines")
    land(s, db, inbox)
    for day in WEEK:
        batch_id = f"{day}/1"
        for table, rows in reference_rows(Path(inbox) / day, batch_id).items():
            actual = sorted(query(db, f"SELECT * FROM {table} WHERE batch_id = ?", (batch_id,)))
            expect.equal(len(actual), len(rows), what=f"the number of rows in {table} for {batch_id}")
            for got, want in zip(actual, rows):
                if got != want:
                    raise CheckFailed(
                        f"In {table} for {batch_id}, the row for line {want[1]} should be {short(want)}, "
                        f"but the staged row is {short(got)}."
                    )


@check(
    "Values are tidied and typed, and nothing is judged",
    category="edge",
    concept="ds.data_cleaning",
    feedback="Strip spaces and capitalise tickers, currencies and account ids; turn '12,000' into the "
    "integer 12000 and a close into a float. Do not refuse what is merely implausible: the 29th's "
    "custodian file holds ACC0049's HBR twice, and both lines belong in staging, because staging "
    "records what arrived. Judging it is part 2's job.",
)
def tidied_and_typed(s):
    db, inbox = fresh_db("chk_tidy.db"), make_inbox("chk_tidy")
    land(s, db, inbox)
    rows = query(
        db,
        "SELECT batch_id, source_line, account_id, ticker, quantity FROM stg_positions "
        "WHERE (batch_id = '2026-10-26/1' AND source_line IN (2, 289, 528, 582)) "
        "OR (batch_id = '2026-10-29/1' AND source_line IN (420, 421)) ORDER BY batch_id, source_line",
    )
    expect.equal(
        rows,
        [
            ("2026-10-26/1", 2, "ACC0001", "ASE", 109200),
            ("2026-10-26/1", 289, "ACC0034", "BMH", 2210),
            ("2026-10-26/1", 528, "ACC0063", "MMU", 2230),
            ("2026-10-26/1", 582, "ACC0070", "HRL", 9600),
            ("2026-10-29/1", 420, "ACC0049", "HBR", 19800),
            ("2026-10-29/1", 421, "ACC0049", "HBR", 18600),
        ],
        what="six staged positions (lines 2, 289, 528 and 582 of the 26th; 420 and 421 of the 29th)",
    )
    types = query(db, "SELECT DISTINCT typeof(quantity) FROM stg_positions")
    expect.equal(types, [("integer",)], what="typeof(quantity) in stg_positions")
    correction = query(
        db, "SELECT price_date, ticker, close FROM stg_prices WHERE batch_id = '2026-10-29/1' AND source_line = 62"
    )
    expect.equal(correction, [("2026-10-27", "PNF", 44.54)], what="line 62 of the 29th's prices.csv, as staged")


@check(
    "A second run stages nothing, changes nothing and leaves the deliveries as they were",
    concept="sql.idempotent_batches",
    feedback="The job must know what it has already done, and it knows only from load_log. Read which "
    "batches are already staged before you read any file, and skip them. Never write into the inbox: "
    "the delivered files are the evidence that staging is compared with.",
)
def run_twice(s):
    db, inbox = fresh_db("chk_twice.db"), make_inbox("chk_twice")
    before = {path.relative_to(inbox).as_posix(): path.read_bytes() for path in Path(inbox).rglob("*") if path.is_file()}
    land(s, db, inbox)
    first = dump(db)
    again = land(s, db, inbox)
    expect.equal(again, [], what=f"a second land({db!r}, {inbox!r})")
    second = dump(db)
    for table in TABLES:
        expect.true(
            first[table] == second[table],
            f"The second run changed `{table}`: it held {len(first[table])} rows after the first run and "
            f"{len(second[table])} after the second, or the rows differ.",
        )
    after = {path.relative_to(inbox).as_posix(): path.read_bytes() for path in Path(inbox).rglob("*") if path.is_file()}
    expect.equal(sorted(after), sorted(before), what="the files in the inbox after two runs")
    for name in before:
        expect.true(after[name] == before[name], f"`{name}` in the inbox was changed by `land`. The deliveries are evidence.")


@check(
    "Each run stages only what is new: later days, and a resend of a day already staged",
    concept="sql.incremental_loads",
    feedback="An incremental load works out what is new by comparing the inbox with the log, not by "
    "looking at dates or clocks. A resend is a new batch (the same date, the next delivery number) and is "
    "staged beside the first delivery, which stays in staging as the record of what was sent.",
)
def incremental(s):
    db = fresh_db("chk_incremental.db")
    inbox = make_inbox("chk_incremental", WEEK[:2])
    expect.equal(land(s, db, inbox), ["2026-10-26/1", "2026-10-27/1"], what="land on the 26th and 27th")
    for day in WEEK[2:]:
        shutil.copytree(Path("inbox") / day, Path(inbox) / day)
    expect.equal(
        land(s, db, inbox), ["2026-10-28/1", "2026-10-29/1", "2026-10-30/1"],
        what="land, once the 28th, 29th and 30th have arrived",
    )
    shutil.rmtree(Path(inbox) / "2026-10-29")
    shutil.copytree(Path("redelivery") / "2026-10-29", Path(inbox) / "2026-10-29")
    expect.equal(land(s, db, inbox), ["2026-10-29/2"], what="land, once the resend of the 29th has replaced the folder")
    expect.equal(
        staged_count(db, "2026-10-29/1"),
        {"stg_securities": 60, "stg_prices": 61, "stg_positions": 608},
        what="the rows staged for 2026-10-29/1 after the resend",
    )
    expect.equal(
        staged_count(db, "2026-10-29/2"),
        {"stg_securities": 60, "stg_prices": 61, "stg_positions": 607},
        what="the rows staged for 2026-10-29/2",
    )
    expect.equal(log(db)["2026-10-29/2"][:4], ("2026-10-29", 2, "staged", 728), what="the load_log row of 2026-10-29/2")


@check(
    "A day whose manifest has not arrived is left alone, and staged once it arrives",
    category="edge",
    concept="sql.incremental_loads",
    feedback="The senders write the manifest last. Until it exists the folder may hold half a file, so "
    "the day is not looked at, not failed and not logged; the days after it are staged as usual.",
)
def still_arriving(s):
    db, inbox = fresh_db("chk_arriving.db"), make_inbox("chk_arriving")
    manifest = Path(inbox) / "2026-10-28" / "manifest.json"
    held = manifest.read_bytes()
    manifest.unlink()
    expect.equal(
        land(s, db, inbox), ["2026-10-26/1", "2026-10-27/1", "2026-10-29/1", "2026-10-30/1"],
        what="land while the 28th has no manifest",
    )
    expect.true(
        "2026-10-28" not in {row[0] for row in log(db).values()},
        "load_log has a row for the 28th, whose manifest had not arrived. A day still arriving is not a batch yet.",
    )
    manifest.write_bytes(held)
    expect.equal(land(s, db, inbox), ["2026-10-28/1"], what="land once the 28th's manifest has arrived")


@check(
    "A file shorter than its manifest fails the batch, stops the run, and is retried when it is whole",
    concept="py.validation",
    feedback="The manifest's row count is how a file cut off in transfer is told from a quiet day. "
    "Compare before writing anything; raise ValueError naming the file; log the batch as failed with "
    "rows_staged 0 and the message; stop the run. When the complete file arrives, the next run stages the "
    "batch and its log row says staged, with no message.",
)
def short_file(s):
    db, inbox = fresh_db("chk_short.db"), make_inbox("chk_short")
    path = Path(inbox) / "2026-10-28" / "positions.csv"
    whole = path.read_text(encoding="utf-8")
    path.write_text("".join(whole.splitlines(keepends=True)[:301]), encoding="utf-8")
    error = land_raises(s, db, inbox, "The 28th's positions.csv holds 300 rows where the manifest promises 607.")
    expect.true(
        isinstance(error, ValueError) and "positions.csv" in str(error),
        f"`land` raised {type(error).__name__}: {error}. A file that does not match its manifest should "
        "raise ValueError with a message naming the file, positions.csv.",
    )
    rows = log(db)
    expect.equal(sorted(rows), ["2026-10-26/1", "2026-10-27/1", "2026-10-28/1"], what="the batch ids in load_log after the failure")
    status, staged, message = rows["2026-10-28/1"][2:]
    expect.equal((status, staged), ("failed", 0), what="(status, rows_staged) of 2026-10-28/1")
    expect.true(bool(message) and "positions.csv" in message, f"The failed batch's message should name the file; it is {short(message)}.")
    expect.equal(
        staged_count(db, "2026-10-28/1"), {"stg_securities": 0, "stg_prices": 0, "stg_positions": 0},
        what="rows staged for the failed batch 2026-10-28/1",
    )
    path.write_text(whole, encoding="utf-8")
    expect.equal(land(s, db, inbox), ["2026-10-28/1", "2026-10-29/1", "2026-10-30/1"], what="land after the complete file arrives")
    expect.equal(log(db)["2026-10-28/1"][2:], ("staged", 727, None), what="(status, rows_staged, message) of 2026-10-28/1 after the retry")


@check(
    "A power cut half-way through a batch leaves none of it in staging, and the next run finishes the job",
    concept="sql.idempotent_batches",
    feedback="Staging a day means many inserts across three tables. If they are committed one by one, or "
    "file by file, a failure in the middle leaves part of the day behind, and the retry stages it again. "
    "Put the batch's rows and its staged log row in one transaction; when it fails, roll back, then log the "
    "failure in a transaction of its own and raise. Batches committed before the failure stay committed.",
)
def power_cut(s):
    db, inbox = fresh_db("chk_cut.db", schema=True), make_inbox("chk_cut")
    execute(
        db,
        "CREATE TRIGGER check_power_cut BEFORE INSERT ON stg_positions FOR EACH ROW "
        "WHEN NEW.batch_id = '2026-10-28/1' AND NEW.source_line = 300 "
        f"BEGIN SELECT RAISE(ABORT, '{POWER_CUT}'); END",
    )
    land_raises(s, db, inbox, "The database fails while the 28th's positions are being staged.")
    expect.equal(
        staged_count(db, "2026-10-28/1"), {"stg_securities": 0, "stg_prices": 0, "stg_positions": 0},
        what="rows left in staging for 2026-10-28/1 after the failure",
    )
    rows = log(db)
    expect.true(
        "2026-10-28/1" in rows,
        "load_log has no row for 2026-10-28/1. A batch that fails is still logged: after the rollback, write "
        "its failed row in a transaction of its own, then raise.",
    )
    expect.equal(rows["2026-10-28/1"][2], "failed", what="the status of 2026-10-28/1 in load_log")
    expect.true(bool(rows["2026-10-28/1"][4]), "The failed batch's load_log row should carry the error's text as its message.")
    expect.equal([b for b in sorted(rows) if rows[b][2] == "staged"], ["2026-10-26/1", "2026-10-27/1"],
                 what="the batches still staged after the failure")
    execute(db, "DROP TRIGGER check_power_cut")
    expect.equal(land(s, db, inbox), ["2026-10-28/1", "2026-10-29/1", "2026-10-30/1"], what="land after the power returns")
    clean = fresh_db("chk_cut_clean.db")
    land(s, clean, make_inbox("chk_cut_clean"))
    expect.true(dump(db) == dump(clean),
                "After the failure and the retry, the database is not the same as after one clean run. "
                "Something of the failed attempt survived it, or the retry added to it.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.validation",
    feedback="Hidden deliveries contain a quantity that is not a number, an empty close, a date that is "
    "not in the calendar, a renamed column and a manifest for another day. Each must fail its batch with "
    "a ValueError naming the file (and the line, for a value), leave nothing of the batch in staging, and "
    "be logged as failed. Another delivery is fine but unusual: its columns are in a different order, it "
    "has an extra column, and it has negative and zero quantities. It must be staged, by column name, "
    "with those quantities as they are.",
)
def bad_values(s):
    cases = [
        ("positions.csv", lambda t: t.replace('ACC0001,CRA,"18,790"', "ACC0001,CRA,n/a"), ("positions.csv", "3")),
        ("prices.csv", lambda t: re.sub(r"(2026-10-26,BWS,)[0-9.]+", r"\1", t), ("prices.csv",)),
        ("prices.csv", lambda t: t.replace("2026-10-26,ALD,", "2026-02-30,ALD,"), ("prices.csv",)),
        ("securities.csv", lambda t: t.replace("security_id,ticker,", "security_id,symbol,", 1), ("securities.csv",)),
        ("manifest.json", lambda t: t.replace('"business_date": "2026-10-26"', '"business_date": "2026-10-27"'), ()),
    ]
    for index, (name, change, must_mention) in enumerate(cases):
        db, inbox = fresh_db(f"chk_bad_{index}.db"), make_inbox(f"chk_bad_{index}", WEEK[:1])
        rewrite(Path(inbox) / "2026-10-26" / name, change)
        error = land_raises(s, db, inbox, "A delivery that cannot be trusted:")
        expect.true(isinstance(error, ValueError), f"A bad delivery raised {type(error).__name__}, not ValueError.")
        for text in must_mention:
            expect.true(text in str(error), "The error should name the file, and the line for a bad value.")
        expect.equal(query(db, "SELECT COUNT(*) FROM stg_securities")[0][0] + query(db, "SELECT COUNT(*) FROM stg_prices")[0][0]
                     + query(db, "SELECT COUNT(*) FROM stg_positions")[0][0], 0, what="rows staged from a failed batch")
        statuses = [row[0] for row in query(db, "SELECT status FROM load_log")]
        expect.equal(statuses, ["failed"], what="the load_log statuses")

    db, inbox = fresh_db("chk_odd.db"), make_inbox("chk_odd", WEEK[:1])

    def reorder(text):
        lines = text.splitlines()
        out = ["quantity,custodian_ref,account_id,ticker"]
        for number, line in enumerate(lines[1:], start=2):
            account, ticker, quantity = next(csv.reader([line]))
            if number == 2:
                quantity = "-1,500"
            if number == 3:
                quantity = "0"
            out.append(f'"{quantity}",R{number},{account},{ticker}')
        return "\n".join(out) + "\n"

    rewrite(Path(inbox) / "2026-10-26" / "positions.csv", reorder)
    expect.equal(land(s, db, inbox), ["2026-10-26/1"], what="land on a delivery with reordered columns")
    expect.equal(
        query(db, "SELECT source_line, account_id, ticker, quantity FROM stg_positions WHERE source_line <= 4 ORDER BY source_line"),
        [(2, "ACC0001", "ASE", -1500), (3, "ACC0001", "CRA", 0), (4, "ACC0001", "CSM", 100100)],
        what="the first three staged positions",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.idempotent_batches",
    feedback="Hidden cases make the database fail at other points: on the first row of a resend, while "
    "an earlier delivery of the same day is already staged, and at the moment the batch's own log row is "
    "written. Each time nothing of the failed batch may remain, the earlier delivery must be untouched, the "
    "failure must be logged and raised, and a retry must leave the database as one clean run would. The "
    "log row and the rows it describes stand or fall together.",
)
def other_failure_points(s):
    db = fresh_db("chk_points.db", schema=True)
    inbox = make_inbox("chk_points")
    land(s, db, inbox)
    shutil.rmtree(Path(inbox) / "2026-10-29")
    shutil.copytree(Path("redelivery") / "2026-10-29", Path(inbox) / "2026-10-29")
    execute(db, "CREATE TRIGGER check_first_row BEFORE INSERT ON stg_securities FOR EACH ROW "
            f"WHEN NEW.batch_id = '2026-10-29/2' BEGIN SELECT RAISE(ABORT, '{POWER_CUT}'); END")
    land_raises(s, db, inbox, "The database fails on the resend's first row.")
    expect.equal(staged_count(db, "2026-10-29/2"), {"stg_securities": 0, "stg_prices": 0, "stg_positions": 0},
                 what="rows of the failed resend")
    expect.equal(staged_count(db, "2026-10-29/1"), {"stg_securities": 60, "stg_prices": 61, "stg_positions": 608},
                 what="rows of the first delivery of the 29th")
    expect.equal(log(db)["2026-10-29/2"][2], "failed", what="the status of 2026-10-29/2")
    execute(db, "DROP TRIGGER check_first_row")
    expect.equal(land(s, db, inbox), ["2026-10-29/2"], what="land after the failure")

    db2 = fresh_db("chk_points_log.db", schema=True)
    inbox2 = make_inbox("chk_points_log")
    for event in ("INSERT", "UPDATE"):
        execute(db2, f"CREATE TRIGGER check_log_{event.lower()} BEFORE {event} ON load_log FOR EACH ROW "
                "WHEN NEW.batch_id = '2026-10-27/1' AND NEW.status = 'staged' "
                f"BEGIN SELECT RAISE(ABORT, '{POWER_CUT}'); END")
    land_raises(s, db2, inbox2, "The database fails as the 27th's log row is written.")
    expect.equal(staged_count(db2, "2026-10-27/1"), {"stg_securities": 0, "stg_prices": 0, "stg_positions": 0},
                 what="rows of a batch whose log row could not be written")
    expect.equal(log(db2).get("2026-10-27/1", (None,) * 5)[2], "failed", what="the status of 2026-10-27/1")
    execute(db2, "DROP TRIGGER check_log_insert")
    execute(db2, "DROP TRIGGER check_log_update")
    land(s, db2, inbox2)
    clean = fresh_db("chk_points_clean.db")
    land(s, clean, make_inbox("chk_points_clean"))
    expect.true(dump(db2) == dump(clean), "After the failure and a retry the database differs from one clean run.")
