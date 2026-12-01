import csv
import shutil
import sqlite3
from pathlib import Path

SCHEMA = Path("quality_schema.sql").read_text(encoding="utf-8")
CHECKS = ["missing_row", "missing_close", "duplicate_key", "unknown_ticker", "stale_close", "price_spike"]

# Each rule selects (date, ticker, source_line) for the batch's failing lines. :batch is the batch id.
RULES = {
    "missing_row": """
        WITH RECURSIVE days(day) AS (
            SELECT MIN(date) FROM feed_staging WHERE batch_id = :batch
            UNION ALL
            SELECT date(day, '+1 day') FROM days
            WHERE day < (SELECT MAX(date) FROM feed_staging WHERE batch_id = :batch)
        ),
        calendar AS (SELECT day FROM days WHERE strftime('%w', day) NOT IN ('0', '6')),
        tickers AS (SELECT DISTINCT ticker FROM feed_staging WHERE batch_id = :batch)
        SELECT day, ticker, NULL FROM (
            SELECT c.day, t.ticker FROM calendar AS c CROSS JOIN tickers AS t
            EXCEPT
            SELECT date, ticker FROM feed_staging WHERE batch_id = :batch
        )""",
    "missing_close": """
        SELECT date, ticker, source_line FROM feed_staging WHERE batch_id = :batch AND close IS NULL""",
    "duplicate_key": """
        SELECT date, ticker, source_line FROM (
            SELECT date, ticker, source_line, COUNT(*) OVER (PARTITION BY date, ticker) AS copies
            FROM feed_staging WHERE batch_id = :batch
        )
        WHERE copies > 1""",
    "unknown_ticker": """
        SELECT f.date, f.ticker, f.source_line
        FROM feed_staging AS f LEFT JOIN securities AS s ON s.ticker = f.ticker
        WHERE f.batch_id = :batch AND s.ticker IS NULL""",
    "stale_close": """
        WITH ordered AS (
            SELECT date, ticker, close, source_line,
                   LAG(close) OVER (PARTITION BY ticker ORDER BY date, source_line) AS previous
            FROM feed_staging WHERE batch_id = :batch
        ),
        runs AS (
            SELECT *, SUM(CASE WHEN close = previous THEN 0 ELSE 1 END)
                          OVER (PARTITION BY ticker ORDER BY date, source_line ROWS UNBOUNDED PRECEDING) AS run
            FROM ordered
        ),
        sized AS (
            SELECT *, COUNT(*) OVER (PARTITION BY ticker, run) AS length,
                      ROW_NUMBER() OVER (PARTITION BY ticker, run ORDER BY date, source_line) AS position
            FROM runs
        )
        SELECT date, ticker, source_line FROM sized
        WHERE close IS NOT NULL AND length >= 4 AND position > 1""",
    "price_spike": """
        WITH neighbours AS (
            SELECT date, ticker, close, source_line,
                   LAG(close)  OVER (PARTITION BY ticker ORDER BY date, source_line) AS previous,
                   LEAD(close) OVER (PARTITION BY ticker ORDER BY date, source_line) AS next
            FROM feed_staging WHERE batch_id = :batch
        )
        SELECT date, ticker, source_line FROM neighbours
        WHERE (close > 1.5 * previous AND close > 1.5 * next)
           OR (close * 1.5 < previous AND close * 1.5 < next)""",
}


def stage(conn, batch_id, feed_path):
    """Every line of the file, as it arrived, with its lineage. Replaces an earlier staging of the batch."""
    name = Path(feed_path).name
    rows = []
    with open(feed_path, encoding="utf-8", newline="") as handle:
        for line, r in enumerate(csv.DictReader(handle), start=2):
            close = float(r["close"]) if r["close"].strip() else None
            rows.append((batch_id, name, line, r["date"], r["ticker"], close, int(r["volume"])))
    conn.execute("DELETE FROM feed_staging WHERE batch_id = ?", (batch_id,))
    conn.executemany("INSERT INTO feed_staging VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
    return len(rows)


def run_checks(conn, batch_id):
    """Write every failure and the report for the batch, replacing earlier ones."""
    conn.execute("DELETE FROM quality_failures WHERE batch_id = ?", (batch_id,))
    conn.execute("DELETE FROM quality_report WHERE batch_id = ?", (batch_id,))
    for name in CHECKS:
        failures = conn.execute(RULES[name], {"batch": batch_id}).fetchall()
        conn.executemany(
            "INSERT INTO quality_failures VALUES (?, ?, ?, ?, ?)",
            [(batch_id, name, date, ticker, line) for date, ticker, line in failures],
        )
        conn.execute(
            "INSERT INTO quality_report VALUES (?, ?, ?, ?)",
            (batch_id, name, len(failures), "fail" if failures else "pass"),
        )


def publish(conn, batch_id):
    """Publish every staged line with a close that no check withheld (a missing row withholds nothing)."""
    conn.execute("DELETE FROM prices_clean WHERE batch_id = ?", (batch_id,))
    conn.execute(
        """
        INSERT INTO prices_clean (date, ticker, close, volume, batch_id, source_file, source_line)
        SELECT f.date, f.ticker, f.close, f.volume, f.batch_id, f.source_file, f.source_line
        FROM feed_staging AS f
        WHERE f.batch_id = :batch AND f.close IS NOT NULL
          AND NOT EXISTS (
              SELECT 1 FROM quality_failures AS q
              WHERE q.batch_id = f.batch_id AND q.source_line = f.source_line
          )
        ON CONFLICT (date, ticker) DO UPDATE SET
            close = excluded.close, volume = excluded.volume, batch_id = excluded.batch_id,
            source_file = excluded.source_file, source_line = excluded.source_line
        """,
        {"batch": batch_id},
    )


def quality_gate(db_path, feed_path, batch_id):
    """Stage the vendor's file, check it, and publish what passes, with lineage.

    Returns {"lines": ..., "published": ..., "withheld": ...}; lines = published + withheld.
    """
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA)
        with conn:  # the batch is staged, checked and published as one unit
            lines = stage(conn, batch_id, feed_path)
            run_checks(conn, batch_id)
            publish(conn, batch_id)
        published = conn.execute("SELECT COUNT(*) FROM prices_clean WHERE batch_id = ?", (batch_id,)).fetchone()[0]
    finally:
        conn.close()
    return {"lines": lines, "published": published, "withheld": lines - published}


if __name__ == "__main__":
    shutil.copyfile("firm.db", "statements.db")
    print(quality_gate("statements.db", "prices_feed_with_gaps.csv", "vendor-2026-10-30"))
    conn = sqlite3.connect("statements.db")
    for row in conn.execute("SELECT check_name, failures, status FROM quality_report"):
        print(row)
    print(conn.execute("SELECT * FROM prices_clean WHERE ticker = 'HVU' AND date BETWEEN '2026-06-24' AND '2026-07-03'").fetchall())
    conn.close()
