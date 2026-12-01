import csv
import shutil
import sqlite3
from pathlib import Path

import pandas as pd

from qcheck import CheckFailed, check, expect, short

FEED = "prices_feed_with_gaps.csv"
NO_ROW = [
    ("2025-11-21", "PNF"), ("2025-11-28", "CFA"), ("2025-12-04", "QWL"), ("2025-12-26", "QLN"),
    ("2026-01-15", "PNF"), ("2026-01-21", "AMM"), ("2026-03-18", "PNF"), ("2026-03-23", "SBT"),
    ("2026-04-17", "PNF"), ("2026-05-28", "SBT"), ("2026-06-19", "AMM"), ("2026-07-07", "JNF"),
    ("2026-09-08", "CFA"), ("2026-09-21", "ALD"), ("2026-09-24", "QLN"),
]
NO_CLOSE = [
    ("2026-01-07", "GRB"), ("2026-02-05", "CFA"), ("2026-03-03", "JNF"), ("2026-04-08", "CFA"),
    ("2026-06-22", "CFA"), ("2026-07-06", "GRB"), ("2026-07-21", "QLN"), ("2026-08-12", "AMM"),
    ("2026-08-24", "RVD"), ("2026-10-15", "JNF"),
]
INCOMPLETE = sorted([(d, t, "no row") for d, t in NO_ROW] + [(d, t, "no close") for d, t in NO_CLOSE])
HVU_RUN = ("HVU", "2026-06-25", "2026-07-02", 337.07, 6)
QWL_RUN = ("QWL", "2026-03-25", "2026-03-27", 6.45, 3)
COLUMNS = {
    "incomplete": ["date", "ticker", "problem"],
    "duplicates": ["date", "ticker", "copies"],
    "invalid": ["date", "ticker", "close", "volume"],
    "unknown_tickers": ["ticker", "rows"],
    "stale_runs": ["ticker", "first_date", "last_date", "close", "days"],
}
CHECKS = ["incomplete", "duplicates", "invalid", "unknown_tickers", "stale_runs"]


# ---- databases the checks build for themselves ------------------------------------------------

def feed_db(name):
    """A copy of the firm's database with the vendor's feed loaded as it arrived."""
    shutil.copyfile("firm.db", name)
    with open(FEED, encoding="utf-8", newline="") as handle:
        rows = [(r["date"], r["ticker"], float(r["close"]) if r["close"] else None, int(r["volume"])) for r in csv.DictReader(handle)]
    conn = sqlite3.connect(name)
    conn.execute("DROP TABLE IF EXISTS feed_prices")
    conn.execute("CREATE TABLE feed_prices (date TEXT, ticker TEXT, close REAL, volume INTEGER)")
    conn.executemany("INSERT INTO feed_prices VALUES (?, ?, ?, ?)", rows)
    conn.commit()
    return conn


def clean_db(name):
    """The same twelve tickers and dates, taken from the firm's own clean prices: nothing wrong with it."""
    shutil.copyfile("firm.db", name)
    conn = sqlite3.connect(name)
    conn.execute("DROP TABLE IF EXISTS feed_prices")
    conn.execute(
        """CREATE TABLE feed_prices AS
           SELECT date, ticker, close, volume FROM prices
           WHERE ticker IN ('ALD','AMM','CFA','GRB','HVU','JNF','NGB','PNF','QLN','QWL','RVD','SBT')
             AND date BETWEEN '2025-11-17' AND '2026-10-30'"""
    )
    conn.commit()
    return conn


def result(s, name, conn, *args):
    """Call one of the player's checks and return its rows as tuples, after checking its shape."""
    label = f"{name}(conn{', ' + ', '.join(map(repr, args)) if args else ''})"
    found = s.call(name, conn, *args)
    if not isinstance(found, pd.DataFrame):
        raise CheckFailed(f"`{label}` should return a DataFrame, but it returned {short(found)}.")
    expect.equal(list(found.columns), COLUMNS[name], what=f"list({label}.columns)")
    rows = []
    for row in found.itertuples(index=False):
        rows.append(tuple(round(float(v), 4) if isinstance(v, float) else (int(v) if hasattr(v, "item") and not isinstance(v, str) else v) for v in row))
    return rows, label


def expect_rows(s, name, conn, want, *args, what=None):
    rows, label = result(s, name, conn, *args)
    label = what or label
    if len(rows) != len(want):
        missing = [w for w in want if w not in rows]
        extra = [r for r in rows if r not in want]
        detail = f" It misses {short(missing[0])}." if missing else (f" It reports {short(extra[0])}, which is not a failure." if extra else "")
        raise CheckFailed(f"`{label}` returned {len(rows)} rows; it should return {len(want)}.{detail}")
    if sorted(rows, key=repr) != sorted(want, key=repr):
        wrong = next(r for r in rows if r not in want)
        raise CheckFailed(f"`{label}` returned {short(wrong)}, which is not one of the failures expected.")
    if rows != want:
        raise CheckFailed(f"`{label}` returned the right rows in the wrong order. Sort them as the brief says.")


# ---- pandas reference rules, for data the checks alter themselves --------------------------

def reference_runs(conn, min_days):
    frame = pd.read_sql_query("SELECT ticker, date, close FROM feed_prices ORDER BY ticker, date", conn)
    out = []
    for ticker, group in frame.groupby("ticker", sort=True):
        closes, dates = list(group["close"]), list(group["date"])
        start = 0
        for i in range(1, len(closes) + 1):
            if i == len(closes) or pd.isna(closes[i]) or closes[i] != closes[start]:
                if not pd.isna(closes[start]) and i - start >= min_days:
                    out.append((ticker, dates[start], dates[i - 1], round(float(closes[start]), 4), i - start))
                start = i
    return out


STALE_SQL = """
WITH ordered AS (
    SELECT ticker, date, close, LAG(close) OVER (PARTITION BY ticker ORDER BY date) AS previous FROM feed_prices
),
runs AS (
    SELECT *, SUM(CASE WHEN close = previous THEN 0 ELSE 1 END)
                  OVER (PARTITION BY ticker ORDER BY date ROWS UNBOUNDED PRECEDING) AS run
    FROM ordered
)
SELECT ticker, MIN(date) AS first_date, MAX(date) AS last_date, MIN(close) AS close, COUNT(*) AS days
FROM runs WHERE close IS NOT NULL GROUP BY ticker, run HAVING COUNT(*) >= ? ORDER BY ticker, first_date
"""


def correct_stale_runs(conn, min_days=4):
    return pd.read_sql_query(STALE_SQL, conn, params=(min_days,))


def stale_runs_never_fails(conn, min_days=4):
    return pd.DataFrame(columns=COLUMNS["stale_runs"])


def stale_runs_cries_wolf(conn, min_days=4):
    return pd.read_sql_query(STALE_SQL, conn, params=(2,))


# ---- checks ---------------------------------------------------------------------------------

@check(
    "incomplete finds the feed's 15 missing rows and 10 empty closes, in date order",
    concept="sql.quality_checks",
    feedback="A missing row cannot be found by looking at the rows that exist. Build what should be there, "
    "every weekday from the first date to the last for every ticker in the feed, and anti-join it with "
    "what is (`NOT EXISTS`, or `LEFT JOIN ... WHERE ... IS NULL`). An empty close is a row that exists "
    "with `close IS NULL`. Sort by date, then ticker.",
)
def completeness(s):
    conn = feed_db("check_feed_a.db")
    try:
        expect_rows(s, "incomplete", conn, INCOMPLETE)
    finally:
        conn.close()


@check(
    "stale_runs finds Highveld's six identical closes, and only that run, at the default of four days",
    concept="sql.quality_checks",
    feedback="A run is a stretch of consecutive rows of one ticker, in date order, with the same close. "
    "Compare each close with the previous one (`LAG`), start a new run whenever they differ, count the "
    "rows in each run and keep those with at least `min_days`. A NULL close is not equal to anything.",
)
def freshness(s):
    conn = feed_db("check_feed_b.db")
    try:
        expect_rows(s, "stale_runs", conn, [HVU_RUN])
        expect_rows(s, "stale_runs", conn, [HVU_RUN, QWL_RUN], 3)
    finally:
        conn.close()


@check(
    "On clean prices every check returns no rows: nothing cries wolf",
    concept="sql.quality_checks",
    feedback="These prices come from the firm's own clean table for the same tickers and dates. A check "
    "that fails clean data trains people to ignore it. Look at what your query counts as a failure: a "
    "calendar that includes weekends, a run that counts a single repeated close, or a join that "
    "multiplies rows.",
)
def no_false_alarms(s):
    conn = clean_db("check_clean.db")
    try:
        for name in CHECKS:
            expect_rows(s, name, conn, [], what=f"{name}(conn) on clean prices")
    finally:
        conn.close()


@check(
    "duplicates reports each repeated key once, with its number of copies",
    concept="sql.quality_checks",
    feedback="Group by the key, `date` and `ticker`, and keep the groups with `HAVING COUNT(*) > 1`. One "
    "row per key, not one per copy.",
)
def uniqueness(s):
    conn = feed_db("check_dupes.db")
    try:
        conn.executescript(
            """
            INSERT INTO feed_prices SELECT * FROM feed_prices WHERE date = '2026-03-02' AND ticker = 'ALD';
            INSERT INTO feed_prices SELECT * FROM feed_prices WHERE date = '2026-05-05' AND ticker = 'GRB' LIMIT 1;
            INSERT INTO feed_prices SELECT * FROM feed_prices WHERE date = '2026-05-05' AND ticker = 'GRB' LIMIT 1;
            """
        )
        expect_rows(s, "duplicates", conn, [("2026-03-02", "ALD", 2), ("2026-05-05", "GRB", 3)])
    finally:
        conn.close()


@check(
    "unknown_tickers finds feed tickers that are not in securities, with their row counts",
    concept="sql.anti_joins",
    feedback="Referential integrity is an anti-join: feed rows whose ticker has no partner in "
    "`securities`. A `LEFT JOIN securities ... WHERE securities.ticker IS NULL`, grouped by ticker.",
)
def referential(s):
    conn = feed_db("check_unknown.db")
    try:
        conn.executescript(
            """
            INSERT INTO feed_prices VALUES ('2026-10-28', 'HLX', 12.50, 10000), ('2026-10-29', 'HLX', 12.55, 9000),
                                           ('2026-10-30', 'HLX', 12.40, 11000), ('2026-10-30', 'ald', 68.90, 120000);
            """
        )
        expect_rows(s, "unknown_tickers", conn, [("HLX", 3), ("ald", 1)])
    finally:
        conn.close()


@check(
    "invalid finds closes that are not above zero and negative volumes",
    category="edge",
    concept="sql.quality_checks",
    feedback="Validity asks whether a value is possible at all: a share cannot close at zero or below, and "
    "a volume cannot be negative. An empty close is a completeness problem, already reported by "
    "`incomplete`; it is not invalid as well.",
)
def validity(s):
    conn = feed_db("check_invalid.db")
    try:
        conn.executescript(
            """
            UPDATE feed_prices SET close = 0 WHERE date = '2026-02-10' AND ticker = 'QLN';
            UPDATE feed_prices SET close = -1.5 WHERE date = '2026-04-01' AND ticker = 'QWL';
            UPDATE feed_prices SET volume = -100 WHERE date = '2026-06-01' AND ticker = 'NGB';
            """
        )
        rows, label = result(s, "invalid", conn)
        expect.equal(
            [(r[0], r[1]) for r in rows],
            [("2026-02-10", "QLN"), ("2026-04-01", "QWL"), ("2026-06-01", "NGB")],
            what=f"the (date, ticker) of each row of {label}",
        )
    finally:
        conn.close()


@check(
    "quality_report summarises the five checks on the feed",
    concept="sql.quality_checks",
    feedback="One row per check, in the order completeness, uniqueness, validity, referential_integrity, "
    "freshness, with the number of rows the check returned (freshness at its default of four days) and "
    "`pass` when that number is zero, otherwise `fail`.",
)
def report(s):
    conn = feed_db("check_report.db")
    try:
        found = s.call("quality_report", conn)
        if not isinstance(found, pd.DataFrame):
            raise CheckFailed(f"`quality_report(conn)` should return a DataFrame, but it returned {short(found)}.")
        expect.equal(list(found.columns), ["check", "failures", "status"], what="list(quality_report(conn).columns)")
        rows = [(str(a), int(b), str(c)) for a, b, c in found.itertuples(index=False)]
        expect.equal(
            rows,
            [("completeness", 25, "fail"), ("uniqueness", 0, "pass"), ("validity", 0, "pass"),
             ("referential_integrity", 0, "pass"), ("freshness", 1, "fail")],
            what="the rows of quality_report(conn) on the feed",
        )
    finally:
        conn.close()


@check(
    "Your tests pass on a correct stale_runs, and catch one that never fails and one that cries wolf",
    concept="se.unit_tests",
    feedback="A check is code, so it needs tests like any other. Each test builds its own small "
    "`feed_prices` in `sqlite3.connect(\":memory:\")`, calls `stale_runs(conn)` and asserts on what comes "
    "back: one where four identical closes in a row must be reported (with their first and last dates and "
    "the number of days), and one where a run of two or three must not. A test that only checks the "
    "columns, or that something is returned, passes whatever the check does.",
)
def tests_of_the_check(s):
    outcomes = s.run_tests(replace={"stale_runs": correct_stale_runs})
    failed = [(name, message) for name, ok, message in outcomes if not ok]
    if failed:
        name, message = failed[0]
        raise CheckFailed(
            f"`{name}` fails against a correct `stale_runs` ({message}). A test that fails on correct code "
            "asserts something that is not true."
        )
    for faulty, fault in [(stale_runs_never_fails, "never reports anything"), (stale_runs_cries_wolf, "reports every repeated close, even two in a row")]:
        caught = [name for name, ok, _ in s.run_tests(replace={"stale_runs": faulty}) if not ok]
        if not caught:
            raise CheckFailed(f"Your tests all pass against a `stale_runs` that {fault}. No test notices.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.quality_checks",
    feedback="A hidden case alters the feed: a whole weekday is missing for every ticker, a new stale run "
    "sits at the very end of a ticker's history, and another repeated close is broken by an empty one. "
    "The calendar comes from the weekdays between the first and last dates, not from the dates in the "
    "feed, so a day nobody sent still counts; a run that reaches the last row is still a run; and an "
    "empty close ends a run.",
)
def altered_feed(s):
    conn = feed_db("check_altered.db")
    try:
        conn.executescript(
            """
            DELETE FROM feed_prices WHERE date = '2026-04-06';
            UPDATE feed_prices SET close = 21.40 WHERE ticker = 'RVD' AND date >= '2026-10-26';
            UPDATE feed_prices SET close = 95.10
                WHERE ticker = 'QLN' AND date BETWEEN '2026-07-16' AND '2026-07-24' AND close IS NOT NULL;
            """
        )
        tickers = [row[0] for row in conn.execute("SELECT DISTINCT ticker FROM feed_prices ORDER BY ticker")]
        want = sorted(INCOMPLETE + [("2026-04-06", t, "no row") for t in tickers])
        expect_rows(s, "incomplete", conn, want, what="incomplete(conn)")
        expect_rows(s, "stale_runs", conn, reference_runs(conn, 4), what="stale_runs(conn)")
    finally:
        conn.close()


@check(
    "Hidden check",
    hidden=True,
    category="quality",
    concept="sql.quality_checks",
    feedback="A hidden case checks that your checks only read. A check that deletes, fills or corrects "
    "the rows it inspects destroys the evidence and makes the next check's answer depend on the order "
    "they ran in. Report failures; leave the data alone.",
)
def read_only(s):
    conn = feed_db("check_readonly.db")
    try:
        before = conn.execute("SELECT * FROM feed_prices ORDER BY rowid").fetchall()
        for name in CHECKS:
            s.call(name, conn)
        s.call("quality_report", conn)
        conn.commit()
        after = conn.execute("SELECT * FROM feed_prices ORDER BY rowid").fetchall()
        expect.true(before == after, "The checks changed feed_prices.")
    finally:
        conn.close()
