import csv
import shutil
import sqlite3
from pathlib import Path

import pandas as pd

from qcheck import CheckFailed, check, expect, short

FEED = "prices_feed_with_gaps.csv"
BATCH = "vendor-2026-10-30"
CHECKS = ["missing_row", "missing_close", "duplicate_key", "unknown_ticker", "stale_close", "price_spike"]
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
STALE = [("2026-06-26", "HVU"), ("2026-06-29", "HVU"), ("2026-06-30", "HVU"), ("2026-07-01", "HVU"), ("2026-07-02", "HVU")]
SPIKES = [("2025-12-11", "SBT"), ("2026-03-18", "AMM"), ("2026-10-08", "PNF")]
REPORT = [
    ("missing_row", 15, "fail"), ("missing_close", 10, "fail"), ("duplicate_key", 0, "pass"),
    ("unknown_ticker", 0, "pass"), ("stale_close", 5, "fail"), ("price_spike", 3, "fail"),
]
TICKERS = "('ALD','AMM','CFA','GRB','HVU','JNF','NGB','PNF','QLN','QWL','RVD','SBT')"


# ---- helpers ------------------------------------------------------------------------------

def database(name):
    for suffix in ["", "-journal"]:
        if Path(name + suffix).exists():
            Path(name + suffix).unlink()
    shutil.copyfile("firm.db", name)
    return name


def query(db, sql, params=()):
    conn = sqlite3.connect(db, timeout=0.5)
    try:
        return conn.execute(sql, params).fetchall()
    except sqlite3.OperationalError as error:
        if "no such table" in str(error):
            raise CheckFailed(
                f"The database has no such table ({error}). Create the gate's tables by running "
                "`quality_schema.sql` first."
            ) from None
        if "locked" in str(error):
            raise CheckFailed("Your function left a transaction open on the database. Commit, and close the connection.") from None
        raise
    finally:
        conn.close()


def gate(s, db, feed, batch, what=None):
    what = what or f'quality_gate("{db}", "{feed}", "{batch}")'
    found = s.call("quality_gate", db, feed, batch)
    expect.is_type(found, dict, what=what)
    expect.equal(sorted(found), ["lines", "published", "withheld"], what=f"the keys of {what}")
    return {key: int(value) for key, value in found.items()}


def file_lines(path):
    """{line number: (date, ticker, close or None, volume)} read straight from the file."""
    with open(path, encoding="utf-8", newline="") as handle:
        return {
            line: (r["date"], r["ticker"], float(r["close"]) if r["close"].strip() else None, int(r["volume"]))
            for line, r in enumerate(csv.DictReader(handle), start=2)
        }


def failures(db, batch, name):
    return sorted(
        (d, t) for d, t in query(db, "SELECT date, ticker FROM quality_failures WHERE batch_id = ? AND check_name = ?", (batch, name))
    )


def write_feed(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["date", "ticker", "close", "volume"])
        for date, ticker, close, volume in rows:
            writer.writerow([date, ticker, "" if close is None else f"{close:.2f}", volume])
    return path


def clean_rows():
    return query(
        "firm.db",
        f"SELECT date, ticker, close, volume FROM prices WHERE ticker IN {TICKERS} "
        "AND date BETWEEN '2025-11-17' AND '2026-10-30' ORDER BY date, ticker",
    )


def reference(path):
    """The gate's rules in pandas: {check name: sorted (date, ticker)}, and the lines withheld."""
    lines = file_lines(path)
    frame = pd.DataFrame(
        [(line, *values) for line, values in lines.items()], columns=["line", "date", "ticker", "close", "volume"]
    )
    known = {row[0] for row in query("firm.db", "SELECT ticker FROM securities")}
    out = {}
    days = [d.strftime("%Y-%m-%d") for d in pd.bdate_range(frame.date.min(), frame.date.max())]
    present = set(zip(frame.date, frame.ticker))
    out["missing_row"] = sorted((d, t) for d in days for t in frame.ticker.unique() if (d, t) not in present)
    withheld = set()
    flagged = {}
    flagged["missing_close"] = frame[frame.close.isna()]
    flagged["duplicate_key"] = frame[frame.duplicated(["date", "ticker"], keep=False)]
    flagged["unknown_ticker"] = frame[~frame.ticker.isin(known)]
    stale, spikes = [], []
    for _, group in frame.sort_values(["date", "line"]).groupby("ticker"):
        closes = list(group.close)
        lines_ = list(group.line)
        start = 0
        for i in range(1, len(closes) + 1):
            if i == len(closes) or pd.isna(closes[i]) or closes[i] != closes[start]:
                if not pd.isna(closes[start]) and i - start >= 4:
                    stale.extend(lines_[start + 1:i])
                start = i
        for i in range(1, len(closes) - 1):
            c, p, n = closes[i], closes[i - 1], closes[i + 1]
            if not (pd.isna(c) or pd.isna(p) or pd.isna(n)) and ((c > 1.5 * p and c > 1.5 * n) or (1.5 * c < p and 1.5 * c < n)):
                spikes.append(lines_[i])
    flagged["stale_close"] = frame[frame.line.isin(stale)]
    flagged["price_spike"] = frame[frame.line.isin(spikes)]
    for name, rows in flagged.items():
        out[name] = sorted(zip(rows.date, rows.ticker))
        withheld |= set(rows.line)
    return out, withheld, lines


def expect_failures(db, batch, name, want, what):
    got = failures(db, batch, name)
    if got != sorted(want):
        missing = [w for w in sorted(want) if w not in got]
        extra = [g for g in got if g not in want]
        detail = f" It misses {short(missing[0])}." if missing else ""
        detail += f" It flags {short(extra[0])}, which passes the rule." if extra else ""
        raise CheckFailed(f"{what}: `{name}` has {len(got)} failures; there should be {len(want)}.{detail}")


# ---- checks ---------------------------------------------------------------------------------

@check(
    "The gate on the vendor's file: 2,985 lines, 2,967 published, 18 withheld, and the report",
    concept="sql.quality_checks",
    feedback="One report row per check, in the order of the brief. `missing_row` is reported but withholds "
    "nothing (there is no line to withhold); every other failure withholds its line. Lines staged must "
    "equal lines published plus lines withheld: that is the gate's own control total.",
)
def feed_report(s):
    db = database("check_feed.db")
    counts = gate(s, db, FEED, BATCH)
    expect.equal(counts, {"lines": 2985, "published": 2967, "withheld": 18}, what=f'quality_gate("check_feed.db", "{FEED}", "{BATCH}")')
    found = query(db, "SELECT check_name, failures, status FROM quality_report WHERE batch_id = ?", (BATCH,))
    order = {name: i for i, name in enumerate(CHECKS)}
    expect.equal(sorted(found, key=lambda r: order.get(r[0], 99)), REPORT, what="the quality_report rows for the batch")


@check(
    "Each failure is recorded against its line: the five repeated Highveld closes, the three spikes, the gaps",
    concept="sql.quality_checks",
    feedback="The first close of Highveld's run is the true close of 25 June; the five that repeat it are "
    "stale. A spike is a close more than 1.5 times, or less than two thirds of, both its neighbours: "
    "Amberley on 18 March, Pennant on 8 October and Sable on 11 December. NGB's fall on its split day is "
    "not a spike: the next close agrees with it. Missing rows carry no line number; every other failure "
    "carries the line it was found on.",
)
def failures_on_feed(s):
    db = database("check_failures.db")
    gate(s, db, FEED, BATCH)
    expect_failures(db, BATCH, "stale_close", STALE, "On the vendor's file")
    expect_failures(db, BATCH, "price_spike", SPIKES, "On the vendor's file")
    expect_failures(db, BATCH, "missing_row", NO_ROW, "On the vendor's file")
    expect_failures(db, BATCH, "missing_close", NO_CLOSE, "On the vendor's file")
    lines = file_lines(FEED)
    for date, ticker, line in query(
        db, "SELECT date, ticker, source_line FROM quality_failures WHERE batch_id = ? AND check_name <> 'missing_row'", (BATCH,)
    ):
        expect.true(
            line in lines and lines[line][:2] == (date, ticker),
            f"The failure for {ticker} on {date} records source_line {line!r}, which is not the line of the file it came from.",
        )
    nulls = query(db, "SELECT COUNT(*) FROM quality_failures WHERE batch_id = ? AND check_name = 'missing_row' AND source_line IS NULL", (BATCH,))
    expect.equal(nulls[0][0], 15, what="the missing_row failures with no source_line")


@check(
    "Every published price carries its lineage: batch, file and line, and the line says exactly that",
    concept="sql.data_lineage",
    feedback="Lineage is a promise that any number on a statement can be traced back to the line it came "
    "from. Stage each line with the file's name (without its folder) and its line number, header being "
    "line 1, and carry both into `prices_clean` unchanged. Counting lines yourself while reading a "
    "DataFrame is easy to get one out: the first data line is line 2.",
)
def lineage(s):
    db = database("check_lineage.db")
    gate(s, db, FEED, BATCH)
    lines = file_lines(FEED)
    published = query(db, "SELECT date, ticker, close, volume, batch_id, source_file, source_line FROM prices_clean")
    expect.equal(len(published), 2967, what="the rows in prices_clean")
    for date, ticker, close, volume, batch, source, line in published:
        expect.true(batch == BATCH and source == FEED, f"A published row records batch {batch!r} and file {source!r}; expected {BATCH!r} and {FEED!r}.")
        found = lines.get(line)
        if found is None:
            raise CheckFailed(
                f"prices_clean holds {ticker} on {date} with source_line {line}, which is not a data line of the "
                "file: the header is line 1, so the first price is on line 2."
            )
        if found[:2] != (date, ticker) or found[2] is None or abs(found[2] - close) > 1e-9 or found[3] != volume:
            raise CheckFailed(
                f"prices_clean holds {ticker} on {date} at {close} with source_line {line}, but line {line} of the "
                f"file reads {short(found)}."
            )


@check(
    "Nothing that failed a check reaches prices_clean; the first close of the stale run does",
    concept="sql.quality_checks",
    feedback="Publish every staged line that has a close and no failure against its line. Withholding the "
    "whole of Highveld's run would also withhold the one genuine close, 25 June; withholding nothing "
    "would put the stale prices on next month's statements.",
)
def withheld(s):
    db = database("check_withheld.db")
    gate(s, db, FEED, BATCH)
    held = set(query(db, "SELECT date, ticker FROM prices_clean"))
    for date, ticker in STALE + SPIKES + NO_CLOSE:
        expect.true((date, ticker) not in held, f"prices_clean holds {ticker} on {date}, which failed a check.")
    expect.true(("2026-06-25", "HVU") in held, "prices_clean has no Highveld close for 25 June: the first close of a run is genuine.")


@check(
    "Running the gate again on the same batch leaves every table as it was",
    concept="sql.pipeline_stages",
    feedback="Each stage replaces the batch's earlier output: staged lines, failures, report rows and "
    "published prices are deleted for the batch and written again. Appending any of them doubles the "
    "failures in the report, or fails on a key.",
)
def twice(s):
    db = database("check_twice.db")
    first = gate(s, db, FEED, BATCH)
    tables = ["feed_staging", "quality_failures", "quality_report", "prices_clean"]
    before = {t: query(db, f"SELECT * FROM {t} ORDER BY 1, 2, 3, 4") for t in tables}
    second = gate(s, db, FEED, BATCH)
    expect.equal(second, first, what="the second quality_gate on the same batch")
    for table in tables:
        after = query(db, f"SELECT * FROM {table} ORDER BY 1, 2, 3, 4")
        expect.true(after == before[table], f"The second run changed `{table}`: it has {len(after)} rows, it had {len(before[table])}.")


@check(
    "On clean prices nothing fails and every line is published",
    concept="sql.quality_checks",
    feedback="These 3,000 lines come from the firm's own clean prices for the same tickers and dates. A "
    "rule that fails any of them cries wolf. Queensway Land's three equal closes in March are genuine; "
    "the largest real one-day move is about 12%; every weekday has a row.",
)
def clean_feed(s):
    path = write_feed("check_clean_feed.csv", clean_rows())
    db = database("check_clean.db")
    counts = gate(s, db, path, "clean", "quality_gate(db, clean_feed, \"clean\")")
    expect.equal(counts, {"lines": 3000, "published": 3000, "withheld": 0}, what="quality_gate on clean prices")
    found = query(db, "SELECT check_name, date, ticker FROM quality_failures WHERE batch_id = 'clean' LIMIT 3")
    expect.true(not found, f"On clean prices the gate recorded failures, for example {short(found[0])}." if found else "")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.quality_checks",
    feedback="A hidden case damages a copy of the clean prices: a line sent twice, a ticker the firm does "
    "not know, a weekday missing for every ticker, a stale run that reaches the last date, a jump on a "
    "ticker's very last line, and a repeated close broken by an empty one. Both copies of a duplicated "
    "line are withheld; a line with no next close cannot be a spike; a run that ends the file is still a "
    "run; an empty close ends a run; and the calendar is every weekday, not the dates the file happens "
    "to contain.",
)
def damaged_copy(s):
    rows = [list(r) for r in clean_rows()]
    rows = [r for r in rows if r[0] != "2026-04-06"]
    rows.append(list(rows[500]))
    rows.append(["2026-05-04", "HLX", 12.5, 10000])
    for r in rows:
        if r[1] == "RVD" and r[0] >= "2026-10-26":
            r[2] = 21.40
        if r[1] == "QLN" and "2026-07-16" <= r[0] <= "2026-07-24":
            r[2] = None if r[0] == "2026-07-21" else 95.10
        if r[1] == "ALD" and r[0] == "2026-10-30":
            r[2] = r[2] * 3
    path = write_feed("check_damaged_feed.csv", sorted(rows, key=lambda r: (r[0], r[1])))
    db = database("check_damaged.db")
    counts = gate(s, db, path, "damaged", "quality_gate(...)")
    want, withheld_lines, lines = reference(path)
    for name in CHECKS:
        expect_failures(db, "damaged", name, want[name], "On a damaged copy of the clean prices")
    expect.equal(counts, {"lines": len(lines), "published": len(lines) - len(withheld_lines), "withheld": len(withheld_lines)}, what="the counts")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.data_lineage",
    feedback="A hidden case sends a second, small batch: the vendor's correction of Highveld's stale "
    "closes. Its prices must be published with its own batch, file and lines, replacing nothing that "
    "the first batch published except the same dates and tickers, and the first batch's report and "
    "rows must be untouched. Each batch's stages act on that batch only.",
)
def correction_batch(s):
    db = database("check_correction.db")
    gate(s, db, FEED, BATCH)
    report_before = query(db, "SELECT * FROM quality_report WHERE batch_id = ? ORDER BY check_name", (BATCH,))
    true = query(
        "firm.db",
        "SELECT date, ticker, close, volume FROM prices WHERE ticker = 'HVU' AND date BETWEEN '2026-06-26' AND '2026-07-02' ORDER BY date",
    )
    path = write_feed("hvu_correction.csv", true)
    counts = gate(s, db, path, "vendor-correction", "quality_gate(...)")
    expect.equal(counts, {"lines": 5, "published": 5, "withheld": 0}, what="the counts")
    found = query(
        db,
        "SELECT date, close, batch_id, source_file, source_line FROM prices_clean WHERE ticker = 'HVU' "
        "AND date BETWEEN '2026-06-26' AND '2026-07-02' ORDER BY date",
    )
    expect.equal(
        [(d, round(c, 2), b, f, l) for d, c, b, f, l in found],
        [(d, round(c, 2), "vendor-correction", "hvu_correction.csv", i) for i, (d, _, c, _) in enumerate(true, start=2)],
        what="the corrected Highveld prices",
    )
    expect.equal(query(db, "SELECT COUNT(*) FROM prices_clean WHERE batch_id = ?", (BATCH,))[0][0], 2967, what="the first batch's rows")
    expect.equal(query(db, "SELECT * FROM quality_report WHERE batch_id = ? ORDER BY check_name", (BATCH,)), report_before, what="the first batch's report")
