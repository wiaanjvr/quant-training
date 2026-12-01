import csv
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

# The two tables, as the reports read them. Do not change the definitions.
SCHEMA = """
CREATE TABLE IF NOT EXISTS positions (
    as_of        TEXT    NOT NULL,
    account_id   TEXT    NOT NULL,
    ticker       TEXT    NOT NULL,
    quantity     INTEGER NOT NULL,
    market_value REAL    NOT NULL,
    currency     TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS load_log (
    batch_id    TEXT    PRIMARY KEY,
    source_file TEXT    NOT NULL,
    rows_loaded INTEGER NOT NULL,
    loaded_at   TEXT    NOT NULL
);
"""


def load_positions_appending(db_path, csv_path):
    """Dev's loader as it runs today. It appends, and it commits after every row. Leave it as it is."""
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    count = 0
    with open(csv_path, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            conn.execute(
                "INSERT INTO positions (as_of, account_id, ticker, quantity, market_value, currency) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (row["as_of"], row["account_id"], row["ticker"], int(row["quantity"]),
                 float(row["market_value"]), row["currency"]),
            )
            conn.commit()
            count += 1
    conn.close()
    return count


def load_positions(db_path, csv_path):
    """Load one day's custodian export into `positions`, replacing any earlier load of that day.

    Returns the number of rows loaded. Raises ValueError, changing nothing, if a row is damaged.
    The rows and the load_log entry are committed together or not at all.
    """
    ...


# Scratch area. Dev's morning, run twice: count what the appending loader leaves behind.
load_positions_appending("scratch.db", "exports/positions_2026-10-27.csv")
load_positions_appending("scratch.db", "exports/positions_2026-10-27.csv")
conn = sqlite3.connect("scratch.db")
print(conn.execute("SELECT as_of, COUNT(*), SUM(quantity) FROM positions GROUP BY as_of").fetchall())
conn.close()
