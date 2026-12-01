# Explore: change the code, run, read the report. Nothing here is graded.
# Two mornings of the custodian's position export are in your workspace.
import csv
import sqlite3

CREATE = """CREATE TABLE IF NOT EXISTS positions (
    as_of TEXT, account_id TEXT, ticker TEXT, quantity INTEGER, market_value REAL, currency TEXT)"""
INSERT = "INSERT INTO positions VALUES (?, ?, ?, ?, ?, ?)"


def read_rows(path):
    """The export's rows as tuples, converted."""
    with open(path, encoding="utf-8", newline="") as handle:
        return [
            (r["as_of"], r["account_id"], r["ticker"], int(r["quantity"]), float(r["market_value"]), r["currency"])
            for r in csv.DictReader(handle)
        ]


def load_appending(db, path, crash_after=None):
    """Dev's loader: appends every row and commits each one. `crash_after` makes the job die part way."""
    conn = sqlite3.connect(db)
    conn.execute(CREATE)
    try:
        for number, row in enumerate(read_rows(path), start=1):
            if crash_after is not None and number > crash_after:
                raise RuntimeError(f"the job died after {crash_after} rows")
            conn.execute(INSERT, row)
            conn.commit()
    finally:
        conn.close()


def report(db):
    """What Naledi's exposure report would see: rows and total shares per day."""
    conn = sqlite3.connect(db)
    rows = conn.execute("SELECT as_of, COUNT(*), SUM(quantity) FROM positions GROUP BY as_of").fetchall()
    conn.close()
    for as_of, count, shares in rows:
        print(f"{as_of}: {count:>5} positions, {shares:>12,} shares")
    return rows


load_appending("explore.db", "positions_2026-10-27.csv")
book = report("explore.db")
