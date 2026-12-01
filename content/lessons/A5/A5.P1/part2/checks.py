import csv
import json
import shutil
import sqlite3
from pathlib import Path

from qcheck import CheckFailed, check, expect, short

WEEK = ["2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30"]
CHECKS = ["positive_close", "positive_quantity", "priced_holding", "relationships_ticker", "unique_position", "unique_price"]
TABLES = ["load_log", "stg_securities", "stg_prices", "stg_positions", "security_master", "prices", "positions", "quality_report"]
POWER_CUT = "disk I/O error (simulated by the check)"
SCHEMA_HINT = (
    "The checks read the tables exactly as `research_schema.sql` defines them. Run that file on every "
    "connection and write into its tables and columns."
)
MASTER = "SELECT security_id, ticker, name, currency, valid_from, valid_to FROM security_master"
PRICES = "SELECT security_id, price_date, close, known_from, known_to FROM prices"
POSITIONS = "SELECT as_of, account_id, security_id, quantity FROM positions"


# ---- helpers ---------------------------------------------------------------------------------


def make_inbox(name, days=WEEK, resend=False):
    folder = Path(name)
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
    for day in days:
        source = Path("redelivery") / day if (resend and day == "2026-10-29") else Path("inbox") / day
        shutil.copytree(source, folder / day)
    return name


def resend(inbox):
    shutil.rmtree(Path(inbox) / "2026-10-29")
    shutil.copytree(Path("redelivery") / "2026-10-29", Path(inbox) / "2026-10-29")


def fresh_db(name, schema=False):
    Path(name).unlink(missing_ok=True)
    if schema:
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
    return {table: sorted(query(db, f"SELECT * FROM {table}"), key=repr) for table in TABLES}


def run(s, name, db, *more):
    result = s.call(name, db, *more)
    call = f"{name}({db!r}{''.join(', ' + repr(m) for m in more)})"
    expect.true(
        isinstance(result, list) and all(isinstance(item, str) for item in result),
        f"`{call}` should return a list of batch ids such as '2026-10-26/1', but it returned {short(result)}.",
    )
    return result


def publish_raises(s, db, what):
    try:
        result = s.fn("publish")(db)
    except CheckFailed:
        raise
    except Exception as error:  # noqa: BLE001
        return error
    raise CheckFailed(f"{what} `publish` should have raised, but it returned {short(result)}.")


def statuses(db):
    return dict(query(db, "SELECT batch_id, status FROM load_log"))


def week_published(s, name):
    """The whole week landed and published, with the resend of the 29th: the database every check wants."""
    db, inbox = fresh_db(f"{name}.db"), make_inbox(name)
    run(s, "land", db, inbox)
    run(s, "publish", db)
    resend(inbox)
    run(s, "land", db, inbox)
    run(s, "publish", db)
    return db, inbox


def rows_of(path):
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return [(reader.line_num, {k: v.strip() for k, v in record.items()}) for record in reader]


def expected_published(inbox, batches):
    """What the published tables must hold after these batches, in this order: computed from the files."""
    master, prices, positions = {}, {}, []
    for batch_id in batches:
        day = batch_id.split("/")[0]
        folder = Path(inbox) / day
        tickers = {}
        for _line, r in rows_of(folder / "securities.csv"):
            fields = [r["ticker"].upper(), r["name"], r["currency"].upper()]
            tickers[fields[0]] = r["security_id"]
            versions = master.setdefault(r["security_id"], [])
            if versions and versions[-1][:3] == fields:
                continue
            if versions:
                versions[-1][4] = day
            versions.append(fields + [day, None])
        for _line, r in rows_of(folder / "prices.csv"):
            key = (tickers[r["ticker"].upper()], r["price_date"])
            versions = prices.setdefault(key, [])
            close = float(r["close"])
            if versions and versions[-1][0] == close:
                continue
            if versions:
                versions[-1][2] = day
            versions.append([close, day, None])
        for _line, r in rows_of(folder / "positions.csv"):
            positions.append((day, r["account_id"].upper(), tickers[r["ticker"].upper()], int(r["quantity"].replace(",", ""))))
    return (
        sorted((sid, *v) for sid, versions in master.items() for v in versions),
        sorted((*key, *v) for key, versions in prices.items() for v in versions),
        sorted(positions),
    )


def compare(actual, expected, table):
    actual = sorted(actual, key=repr)
    expected = sorted(expected, key=repr)
    missing = [row for row in expected if row not in actual]
    extra = [row for row in actual if row not in expected]
    if missing or extra:
        detail = f" For example, it lacks {short(missing[0])}." if missing else ""
        if extra:
            detail += f" It holds {short(extra[0])}, which it should not."
        raise CheckFailed(f"`{table}` holds {len(actual)} rows; it should hold {len(expected)}.{detail}")


def edit(path, change):
    path = Path(path)
    path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")


def set_count(folder, name, delta):
    """Keep a check's edited file consistent with its manifest, as a sender would."""
    path = Path(folder) / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["files"][name] += delta
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


# ---- checks ----------------------------------------------------------------------------------


@check(
    "The week publishes the 26th, 27th and 28th, then stops at the 29th's first delivery",
    concept="sql.quality_checks",
    feedback="Publish one date at a time and stop at the first batch that fails a check. The 29th's "
    "first delivery fails `unique_position`, so it becomes blocked, with a message naming the check; the "
    "30th stays staged, because a date is never stepped over.",
)
def until_blocked(s):
    db, inbox = fresh_db("chk_first.db"), make_inbox("chk_first")
    run(s, "land", db, inbox)
    expect.equal(run(s, "publish", db), ["2026-10-26/1", "2026-10-27/1", "2026-10-28/1"], what=f"publish({db!r})")
    expect.equal(
        statuses(db),
        {"2026-10-26/1": "published", "2026-10-27/1": "published", "2026-10-28/1": "published",
         "2026-10-29/1": "blocked", "2026-10-30/1": "staged"},
        what="the status of each batch in load_log",
    )
    message = query(db, "SELECT message FROM load_log WHERE batch_id = '2026-10-29/1'")[0][0]
    expect.true(bool(message) and "unique_position" in message,
                f"The blocked batch's message should name the check that failed; it is {short(message)}.")


@check(
    "quality_report holds six results for every batch that was checked",
    concept="sql.dbt_tests",
    feedback="Each check is a query; its failures are the rows it returns. One row per account and "
    "ticker that repeats, not one per repeated line: the 29th's duplicate is one failure. Every checked "
    "batch gets all six results, passes included, so that a clean result is recorded as a fact rather "
    "than inferred from silence. The 30th was never checked, so it has none.",
)
def quality_report(s):
    db, inbox = fresh_db("chk_quality.db"), make_inbox("chk_quality")
    run(s, "land", db, inbox)
    run(s, "publish", db)
    expected = [(f"{day}/1", name, 0, "pass") for day in WEEK[:3] for name in CHECKS]
    expected += [("2026-10-29/1", name, 1 if name == "unique_position" else 0,
                  "fail" if name == "unique_position" else "pass") for name in CHECKS]
    actual = query(db, "SELECT batch_id, check_name, failures, status FROM quality_report")
    compare(actual, expected, "quality_report")


@check(
    "A blocked batch publishes nothing, and is not checked again",
    concept="sql.quality_checks",
    feedback="Blocking is all or nothing. Nothing of the 29th's first delivery may reach security_master, "
    "prices or positions: not its positions, and not the correction of Pennant's close that it also "
    "carries. A second publish finds the same blocked batch and stops without touching anything.",
)
def blocked_is_blocked(s):
    db, inbox = fresh_db("chk_blocked.db"), make_inbox("chk_blocked")
    run(s, "land", db, inbox)
    run(s, "publish", db)
    expect.equal(sorted({row[0] for row in query(db, "SELECT as_of FROM positions")}), WEEK[:3],
                 what="the as_of dates in positions")
    expect.equal(query(db, PRICES + " WHERE security_id = 'SEC0051' AND price_date = '2026-10-27'"),
                 [("SEC0051", "2026-10-27", 44.4, "2026-10-27", None)],
                 what="the versions of Pennant's (SEC0051) close for the 27th while the 29th is blocked")
    later = query(db, "SELECT COUNT(*) FROM prices WHERE known_from >= '2026-10-29' OR price_date >= '2026-10-29'")[0][0]
    expect.equal(later, 0, what="the price versions from the 29th or later")
    before = dump(db)
    expect.equal(run(s, "publish", db), [], what="a second publish while the 29th is blocked")
    expect.true(dump(db) == before, "The second publish changed the database. A blocked batch is not checked again.")


@check(
    "Lindisfarne keeps one security_id, with LDR until the 28th and LFG from it",
    concept="sql.security_master",
    feedback="The security master is keyed by the permanent security_id. When a ticker or a name "
    "changes, close the current version on the business date and add a new one from that date. When "
    "nothing changes, add nothing: sixty securities over five days with one rename is 61 versions, not "
    "300. Publishing again afterwards must find nothing to do.",
)
def master_history(s):
    db, inbox = week_published(s, "chk_master")
    expect.equal(statuses(db).get("2026-10-30/1"), "published", what="the status of 2026-10-30/1 after the resend")
    expect.equal(
        query(db, MASTER + " WHERE security_id = 'SEC0026' ORDER BY valid_from"),
        [("SEC0026", "LDR", "Lindisfarne Retail", "USD", "2026-10-26", "2026-10-28"),
         ("SEC0026", "LFG", "Lindisfarne Group", "USD", "2026-10-28", None)],
        what="the versions of SEC0026 in security_master",
    )
    batches = ["2026-10-26/1", "2026-10-27/1", "2026-10-28/1", "2026-10-29/2", "2026-10-30/1"]
    master, _prices, _positions = expected_published(inbox, batches)
    compare(query(db, MASTER), master, "security_master")
    as_of = "SELECT ticker FROM security_master WHERE security_id = 'SEC0026' AND valid_from <= ? AND (valid_to IS NULL OR ? < valid_to)"
    expect.equal(query(db, as_of, ("2026-10-27", "2026-10-27")), [("LDR",)], what="SEC0026's ticker on the 27th")
    expect.equal(query(db, as_of, ("2026-10-28", "2026-10-28")), [("LFG",)], what="SEC0026's ticker on the 28th")
    before = dump(db)
    expect.equal(run(s, "publish", db), [], what="publish once everything is published")
    expect.true(dump(db) == before, "Publishing again changed the database.")


@check(
    "Pennant's restated close keeps both versions: what was known, and when",
    concept="sql.point_in_time",
    feedback="A restatement never overwrites. The 27th's delivery said 44.40; the 29th's resend "
    "corrected it to 44.54. The first version has `known_from` the 27th and `known_to` the 29th; the "
    "second is known from the 29th on. Both are dated by the business date of the batch, not by the price date. A close that arrives "
    "again unchanged is not a new version.",
)
def restated_close(s):
    db, inbox = week_published(s, "chk_restated")
    expect.equal(
        query(db, PRICES + " WHERE security_id = 'SEC0051' AND price_date = '2026-10-27' ORDER BY known_from"),
        [("SEC0051", "2026-10-27", 44.4, "2026-10-27", "2026-10-29"),
         ("SEC0051", "2026-10-27", 44.54, "2026-10-29", None)],
        what="the versions of Pennant's (SEC0051) close for the 27th",
    )
    known = ("SELECT close FROM prices WHERE security_id = 'SEC0051' AND price_date = '2026-10-27' "
             "AND known_from <= ? AND (known_to IS NULL OR ? < known_to)")
    expect.equal(query(db, known, ("2026-10-28", "2026-10-28")), [(44.4,)], what="the close for the 27th as known on the 28th")
    expect.equal(query(db, known, ("2026-10-30", "2026-10-30")), [(44.54,)], what="the close for the 27th as known on the 30th")
    _master, prices, _positions = expected_published(inbox, ["2026-10-26/1", "2026-10-27/1", "2026-10-28/1", "2026-10-29/2", "2026-10-30/1"])
    compare(query(db, PRICES), prices, "prices")


@check(
    "Positions are published by security_id, one snapshot per business day",
    concept="sql.security_master",
    feedback="Each position's ticker is turned into a security_id through its own batch's securities "
    "file, so that LDR on the 27th and LFG on the 28th are the same holding. Every day has its own 607 "
    "positions, tidied as staging holds them, with the 29th's from the resend.",
)
def positions_published(s):
    db, inbox = week_published(s, "chk_positions")
    _master, _prices, positions = expected_published(inbox, ["2026-10-26/1", "2026-10-27/1", "2026-10-28/1", "2026-10-29/2", "2026-10-30/1"])
    compare(query(db, POSITIONS), positions, "positions")
    expect.equal(
        query(db, POSITIONS + " WHERE account_id = 'ACC0034' AND security_id = 'SEC0026' ORDER BY as_of"),
        [(day, "ACC0034", "SEC0026", 1950 if day == "2026-10-30" else 2630) for day in WEEK],
        what="ACC0034's Lindisfarne (SEC0026) position on each day",
    )


@check(
    "A failure in the middle of publishing a batch leaves none of it, and the next run publishes it",
    concept="sql.idempotent_batches",
    feedback="Publishing a batch writes to four tables and changes its status. If the database fails "
    "after the security master has been updated but before the positions are in, a version from a day "
    "that was never published survives, and the retry builds on it. Run the checks, the publication and "
    "the status change in one transaction; on an error, let it roll back, leave the batch staged, and raise.",
)
def power_cut(s):
    db, inbox = fresh_db("chk_cut.db", schema=True), make_inbox("chk_cut")
    run(s, "land", db, inbox)
    execute(db, "CREATE TRIGGER check_power_cut BEFORE INSERT ON positions FOR EACH ROW "
            f"WHEN NEW.as_of = '2026-10-28' BEGIN SELECT RAISE(ABORT, '{POWER_CUT}'); END")
    publish_raises(s, db, "The database fails while the 28th's positions are being published.")
    expect.equal(statuses(db)["2026-10-28/1"], "staged", what="the status of 2026-10-28/1 after the failure")
    expect.equal(
        query(db, "SELECT COUNT(*) FROM security_master WHERE valid_from = '2026-10-28' OR valid_to = '2026-10-28'")[0][0],
        0, what="versions of the security master opened or closed by the failed batch of the 28th",
    )
    expect.equal(query(db, "SELECT COUNT(*) FROM prices WHERE known_from = '2026-10-28'")[0][0], 0,
                 what="price versions written by the failed batch")
    expect.equal(query(db, "SELECT COUNT(*) FROM quality_report WHERE batch_id = '2026-10-28/1'")[0][0], 0,
                 what="quality_report rows of the failed batch")
    execute(db, "DROP TRIGGER check_power_cut")
    expect.equal(run(s, "publish", db), ["2026-10-28/1"], what="publish after the power returns")
    clean, clean_inbox = fresh_db("chk_cut_clean.db"), make_inbox("chk_cut_clean")
    run(s, "land", clean, clean_inbox)
    run(s, "publish", clean)
    expect.true(dump(db) == dump(clean), "After the failure and the retry the database differs from one clean run.")


@check(
    "A day still arriving holds back every later day, which publish when it arrives",
    category="edge",
    concept="sql.incremental_loads",
    feedback="The next date to publish is the business day after the last one published. If its "
    "delivery has not been staged, publishing stops, even though later days are ready, and resumes from "
    "that date once it lands. Remember the weekend: the business day after Friday is Monday.",
)
def waits_for_gaps(s):
    db, inbox = fresh_db("chk_gap.db"), make_inbox("chk_gap", resend=True)
    manifest = Path(inbox) / "2026-10-28" / "manifest.json"
    held = manifest.read_bytes()
    manifest.unlink()
    run(s, "land", db, inbox)
    expect.equal(run(s, "publish", db), ["2026-10-26/1", "2026-10-27/1"], what="publish while the 28th is still arriving")
    manifest.write_bytes(held)
    run(s, "land", db, inbox)
    expect.equal(run(s, "publish", db), ["2026-10-28/1", "2026-10-29/2", "2026-10-30/1"], what="publish once the 28th has landed")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.dbt_tests",
    feedback="Hidden deliveries break each rule in turn: a position in a ticker the vendor does not "
    "list, a quantity of zero, a negative close, a held security with no close for the day, and the same "
    "close sent twice with different values. Each must block its batch with the right check failing, "
    "counted as the rows its query returns (an unknown, unpriced ticker fails two checks), and nothing "
    "published. A blocked first day must also hold back the day after it.",
)
def every_rule_blocks(s):
    def unknown_ticker(folder):
        edit(folder / "positions.csv", lambda t: t.replace("ACC0001,CRA,", "ACC0001,ZZQ,", 1))

    def zero_and_negative(folder):
        edit(folder / "positions.csv", lambda t: t.replace('ACC0001,CRA,"18,790"', "ACC0001,CRA,0", 1))
        edit(folder / "prices.csv", lambda t: t.replace("2026-10-26,ALD,", "2026-10-26,ALD,-", 1))

    def unpriced(folder):
        edit(folder / "prices.csv", lambda t: "".join(line for line in t.splitlines(keepends=True) if ",ASE," not in line))
        set_count(folder, "prices.csv", -1)

    def twice(folder):
        edit(folder / "prices.csv", lambda t: t + "2026-10-26,BWS,1.23\n")
        set_count(folder, "prices.csv", 1)

    cases = [
        (unknown_ticker, {"relationships_ticker": 1, "priced_holding": 1}),
        (zero_and_negative, {"positive_quantity": 1, "positive_close": 1}),
        (unpriced, {"priced_holding": 1}),
        (twice, {"unique_price": 1}),
    ]
    for index, (change, failing) in enumerate(cases):
        db, inbox = fresh_db(f"chk_rule_{index}.db"), make_inbox(f"chk_rule_{index}", WEEK[:2])
        change(Path(inbox) / "2026-10-26")
        run(s, "land", db, inbox)
        expect.equal(run(s, "publish", db), [], what="publish on a delivery that breaks a rule")
        expect.equal(statuses(db), {"2026-10-26/1": "blocked", "2026-10-27/1": "staged"}, what="the statuses")
        expect.equal(
            dict(query(db, "SELECT check_name, failures FROM quality_report WHERE batch_id = '2026-10-26/1'")),
            {name: failing.get(name, 0) for name in CHECKS},
            what="the failures recorded for the batch",
        )
        published = sum(query(db, f"SELECT COUNT(*) FROM {t}")[0][0] for t in ("security_master", "prices", "positions"))
        expect.equal(published, 0, what="rows published from a blocked batch")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.point_in_time",
    feedback="A hidden week changes things on its last day: a company is renamed without a new ticker, "
    "a new security is listed, an earlier close is corrected, and a correction the firm already holds is "
    "sent again. A changed name is a new version like a changed ticker; a new security starts its history "
    "on the day it first appears; a correction closes the version it replaces on the business date of the "
    "batch that brought it; and a value the firm already believes adds no version at all. Then the "
    "following Monday arrives: the business day after a Friday is the Monday.",
)
def versions_only_when_changed(s):
    db, inbox = fresh_db("chk_versions.db"), make_inbox("chk_versions", resend=True)
    friday = Path(inbox) / "2026-10-30"
    edit(friday / "securities.csv", lambda t: t.replace("Abbey Estates", "Abbey Estates Holdings") + "SEC0061,NWX,Newbury Wax,GBP\n")
    set_count(friday, "securities.csv", 1)
    edit(friday / "prices.csv", lambda t: t + "2026-10-30,NWX,4.10\n2026-10-27,PNF,44.54\n2026-10-28,PNF,44.85\n")
    set_count(friday, "prices.csv", 3)
    run(s, "land", db, inbox)
    expect.equal(len(run(s, "publish", db)), 5, what="the number of batches published")
    master, prices, positions = expected_published(inbox, ["2026-10-26/1", "2026-10-27/1", "2026-10-28/1", "2026-10-29/2", "2026-10-30/1"])
    compare(query(db, MASTER), master, "security_master")
    compare(query(db, PRICES), prices, "prices")
    compare(query(db, POSITIONS), positions, "positions")
    monday = Path(inbox) / "2026-11-02"
    shutil.copytree(Path("inbox") / "2026-10-30", monday)
    for name in ("manifest.json", "prices.csv"):
        edit(monday / name, lambda t: t.replace("2026-10-30", "2026-11-02"))
    run(s, "land", db, inbox)
    expect.equal(run(s, "publish", db), ["2026-11-02/1"], what="publish once Monday's delivery has landed")
