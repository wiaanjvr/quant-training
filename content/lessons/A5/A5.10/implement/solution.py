import csv
import shutil
import sqlite3

import pandas as pd


def load_feed(db_path, csv_path):
    """Load the vendor's price feed into `feed_prices`, as it arrived: an empty close becomes NULL."""
    with open(csv_path, encoding="utf-8", newline="") as handle:
        rows = [
            (r["date"], r["ticker"], float(r["close"]) if r["close"] else None, int(r["volume"]))
            for r in csv.DictReader(handle)
        ]
    conn = sqlite3.connect(db_path)
    try:
        with conn:
            conn.execute("DROP TABLE IF EXISTS feed_prices")
            conn.execute("CREATE TABLE feed_prices (date TEXT, ticker TEXT, close REAL, volume INTEGER)")
            conn.executemany("INSERT INTO feed_prices VALUES (?, ?, ?, ?)", rows)
    finally:
        conn.close()


# Each check returns its failures as rows: an empty result is a pass.

def incomplete(conn):
    """Completeness: (date, ticker, problem) for every weekday and feed ticker with no row ('no row')
    or with no close ('no close'), sorted by date and ticker."""
    return pd.read_sql_query(
        """
        WITH RECURSIVE days(day) AS (
            SELECT MIN(date) FROM feed_prices
            UNION ALL
            SELECT date(day, '+1 day') FROM days WHERE day < (SELECT MAX(date) FROM feed_prices)
        ),
        calendar AS (SELECT day FROM days WHERE strftime('%w', day) NOT IN ('0', '6')),
        tickers AS (SELECT DISTINCT ticker FROM feed_prices)
        SELECT c.day AS date, t.ticker, 'no row' AS problem
        FROM calendar AS c CROSS JOIN tickers AS t
        WHERE NOT EXISTS (SELECT 1 FROM feed_prices AS f WHERE f.date = c.day AND f.ticker = t.ticker)
        UNION ALL
        SELECT date, ticker, 'no close' FROM feed_prices WHERE close IS NULL
        ORDER BY date, ticker
        """,
        conn,
    )


def duplicates(conn):
    """Uniqueness: (date, ticker, copies) for every key that appears more than once."""
    return pd.read_sql_query(
        """
        SELECT date, ticker, COUNT(*) AS copies
        FROM feed_prices
        GROUP BY date, ticker
        HAVING COUNT(*) > 1
        ORDER BY date, ticker
        """,
        conn,
    )


def invalid(conn):
    """Validity: rows whose close is not above zero or whose volume is negative."""
    return pd.read_sql_query(
        """
        SELECT date, ticker, close, volume
        FROM feed_prices
        WHERE close <= 0 OR volume < 0
        ORDER BY date, ticker
        """,
        conn,
    )


def unknown_tickers(conn):
    """Referential integrity: feed tickers with no row in `securities` (an anti-join), and their rows."""
    return pd.read_sql_query(
        """
        SELECT f.ticker, COUNT(*) AS rows
        FROM feed_prices AS f
        LEFT JOIN securities AS s ON s.ticker = f.ticker
        WHERE s.ticker IS NULL
        GROUP BY f.ticker
        ORDER BY f.ticker
        """,
        conn,
    )


def stale_runs(conn, min_days=4):
    """Freshness: runs of at least `min_days` consecutive rows of one ticker with the same close."""
    return pd.read_sql_query(
        """
        WITH ordered AS (
            SELECT ticker, date, close,
                   LAG(close) OVER (PARTITION BY ticker ORDER BY date) AS previous
            FROM feed_prices
        ),
        runs AS (
            SELECT ticker, date, close,
                   SUM(CASE WHEN close = previous THEN 0 ELSE 1 END)
                       OVER (PARTITION BY ticker ORDER BY date ROWS UNBOUNDED PRECEDING) AS run
            FROM ordered
        )
        SELECT ticker, MIN(date) AS first_date, MAX(date) AS last_date, MIN(close) AS close, COUNT(*) AS days
        FROM runs
        WHERE close IS NOT NULL
        GROUP BY ticker, run
        HAVING COUNT(*) >= ?
        ORDER BY ticker, first_date
        """,
        conn,
        params=(min_days,),
    )


def quality_report(conn):
    """One row per check: its name, the number of failures it found, and 'pass' or 'fail'."""
    results = [
        ("completeness", incomplete(conn)),
        ("uniqueness", duplicates(conn)),
        ("validity", invalid(conn)),
        ("referential_integrity", unknown_tickers(conn)),
        ("freshness", stale_runs(conn)),
    ]
    return pd.DataFrame(
        [(name, len(found), "pass" if found.empty else "fail") for name, found in results],
        columns=["check", "failures", "status"],
    )


# Tests for the freshness check: each builds a small feed of its own in memory.

def feed(*closes, ticker="HVU"):
    """An in-memory feed_prices holding one close per weekday from Monday 22 June 2026."""
    days = pd.bdate_range("2026-06-22", periods=len(closes)).strftime("%Y-%m-%d")
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE feed_prices (date TEXT, ticker TEXT, close REAL, volume INTEGER)")
    conn.executemany("INSERT INTO feed_prices VALUES (?, ?, ?, 1000)", [(d, ticker, c) for d, c in zip(days, closes)])
    return conn


def test_stale_runs_reports_four_identical_closes():
    found = stale_runs(feed(330.43, 337.07, 337.07, 337.07, 337.07, 335.11))
    assert list(found.itertuples(index=False, name=None)) == [("HVU", "2026-06-23", "2026-06-26", 337.07, 4)]


def test_stale_runs_ignores_three_identical_closes():
    found = stale_runs(feed(6.41, 6.45, 6.45, 6.45, 6.52))
    assert found.empty


if __name__ == "__main__":
    shutil.copyfile("firm.db", "quality.db")
    load_feed("quality.db", "prices_feed_with_gaps.csv")
    conn = sqlite3.connect("quality.db")
    print(quality_report(conn))
    print(stale_runs(conn))
    print(incomplete(conn).head())
    conn.close()
