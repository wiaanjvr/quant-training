import sqlite3
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id TEXT    PRIMARY KEY,
    account_id     TEXT    NOT NULL,
    date           TEXT    NOT NULL,
    type           TEXT    NOT NULL,
    ticker         TEXT,
    quantity       INTEGER,
    price          REAL,
    amount         REAL    NOT NULL,
    currency       TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS load_state (
    feed            TEXT PRIMARY KEY,
    high_water_mark TEXT NOT NULL,
    updated_at      TEXT NOT NULL
);
"""

COLUMNS = "transaction_id, account_id, date, type, ticker, quantity, price, amount, currency"

# An upsert: a row the target already holds is replaced, never duplicated.
UPSERT = f"""
INSERT INTO transactions ({COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT (transaction_id) DO UPDATE SET
    account_id = excluded.account_id,
    date       = excluded.date,
    type       = excluded.type,
    ticker     = excluded.ticker,
    quantity   = excluded.quantity,
    price      = excluded.price,
    amount     = excluded.amount,
    currency   = excluded.currency
"""


def read_source(source_path, sql, params):
    """Run one query on the order system's database, opened read-only, and return its rows."""
    source = sqlite3.connect(f"file:{source_path}?mode=ro", uri=True)
    try:
        return source.execute(sql, params).fetchall()
    finally:
        source.close()


def open_target(target_path):
    target = sqlite3.connect(target_path)
    target.executescript(SCHEMA)
    return target


def high_water_mark(target):
    """The largest transaction_id loaded so far, or '' (below every id) if nothing has been loaded."""
    row = target.execute("SELECT high_water_mark FROM load_state WHERE feed = 'transactions'").fetchone()
    return row[0] if row else ""


def load_increment(source_path, target_path):
    """Copy the source transactions whose id is above the target's high-water mark.

    Returns the number of rows copied. The rows and the new mark are committed together.
    """
    target = open_target(target_path)
    try:
        mark = high_water_mark(target)
        # Ids are fixed-width text (T000001...), so text order is issue order.
        rows = read_source(
            source_path,
            f"SELECT {COLUMNS} FROM transactions WHERE transaction_id > ? ORDER BY transaction_id",
            (mark,),
        )
        if not rows:
            return 0
        with target:
            target.executemany(UPSERT, rows)
            target.execute(
                """
                INSERT INTO load_state (feed, high_water_mark, updated_at) VALUES ('transactions', ?, ?)
                ON CONFLICT (feed) DO UPDATE SET
                    high_water_mark = excluded.high_water_mark,
                    updated_at      = excluded.updated_at
                """,
                (rows[-1][0], datetime.now(timezone.utc).isoformat(timespec="seconds")),
            )
        return len(rows)
    finally:
        target.close()


def backfill(source_path, target_path, first_date, last_date):
    """Make the target's transactions dated first_date..last_date (inclusive) match the source.

    Returns the number of source rows in the range. Leaves the high-water mark alone.
    """
    rows = read_source(
        source_path,
        f"SELECT {COLUMNS} FROM transactions WHERE date BETWEEN ? AND ? ORDER BY transaction_id",
        (first_date, last_date),
    )
    target = open_target(target_path)
    try:
        with target:
            target.execute("DELETE FROM transactions WHERE date BETWEEN ? AND ?", (first_date, last_date))
            target.executemany(UPSERT, rows)  # an upsert in case a corrected row moved into the range
        return len(rows)
    finally:
        target.close()


if __name__ == "__main__":
    print("first morning:", load_increment("firm.db", "research.db"), "rows")
    print("again:", load_increment("firm.db", "research.db"), "rows")
    print("backfill of the week of 19 October:", backfill("firm.db", "research.db", "2026-10-19", "2026-10-23"), "rows")
    conn = sqlite3.connect("research.db")
    print(conn.execute("SELECT * FROM load_state").fetchall())
    conn.close()
