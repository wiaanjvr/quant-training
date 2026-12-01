# Explore: change the code, run, read the output. Nothing here is graded.
# The vendor's price feed is loaded into an in-memory database; the firm's database is attached as `firm`.
import csv
import sqlite3

import pandas as pd

conn = sqlite3.connect(":memory:")
conn.execute("ATTACH DATABASE 'firm.db' AS firm")
conn.execute("CREATE TABLE feed_prices (date TEXT, ticker TEXT, close REAL, volume INTEGER)")
with open("prices_feed_with_gaps.csv", encoding="utf-8", newline="") as handle:
    conn.executemany(
        "INSERT INTO feed_prices VALUES (?, ?, ?, ?)",
        [(r["date"], r["ticker"], float(r["close"]) if r["close"] else None, int(r["volume"])) for r in csv.DictReader(handle)],
    )


def sql(query, *params):
    """Run a query and return its rows as a DataFrame."""
    return pd.read_sql_query(query, conn, params=params)


print(sql("SELECT COUNT(*) AS lines, COUNT(DISTINCT ticker) AS tickers, MIN(date) AS first, MAX(date) AS last FROM feed_prices"))

# Freshness: runs of identical closes, numbered with LAG and a running sum (gaps and islands).
MIN_DAYS = 6
runs = sql(
    """
    WITH ordered AS (
        SELECT ticker, date, close, LAG(close) OVER (PARTITION BY ticker ORDER BY date) AS previous
        FROM feed_prices
    ),
    numbered AS (
        SELECT *, SUM(CASE WHEN close = previous THEN 0 ELSE 1 END)
                      OVER (PARTITION BY ticker ORDER BY date ROWS UNBOUNDED PRECEDING) AS run
        FROM ordered
    )
    SELECT ticker, MIN(date) AS first_date, MAX(date) AS last_date, close, COUNT(*) AS days
    FROM numbered WHERE close IS NOT NULL
    GROUP BY ticker, run HAVING COUNT(*) >= ?
    ORDER BY ticker, first_date
    """,
    MIN_DAYS,
)
print(runs)
