import csv
import sqlite3

import pandas as pd

STAGING = """
DROP TABLE IF EXISTS custodian_positions;
DROP TABLE IF EXISTS book_positions;
CREATE TABLE custodian_positions (account_id TEXT, ticker TEXT, quantity INTEGER, PRIMARY KEY (account_id, ticker));
CREATE TABLE book_positions (account_id TEXT, ticker TEXT, quantity INTEGER, PRIMARY KEY (account_id, ticker));
"""


def read_custodian(path):
    """The custodian's statement: (positions, stated total quantity).

    Skips the preamble above the header and stops at the TOTAL line, whose quantity is the stated
    control total. Tickers are stripped and upper-cased; a line sent twice is kept once.
    """
    positions = {}
    stated = None
    with open(path, encoding="utf-8", newline="") as handle:
        lines = csv.reader(handle)
        for fields in lines:
            if fields and fields[0] == "Account":
                header = fields
                break
        for fields in lines:
            row = dict(zip(header, fields))
            quantity = int(row["Quantity"].replace(",", ""))
            if row["Account"] == "TOTAL":
                stated = quantity
                break
            key = (row["Account"].strip(), row["Ticker"].strip().upper())
            if key in positions and positions[key] != quantity:
                raise ValueError(f"{key} appears twice with different quantities")
            positions[key] = quantity
    if stated is None:
        raise ValueError("the statement has no TOTAL line: it may be incomplete")
    return [(account, ticker, quantity) for (account, ticker), quantity in positions.items()], stated


def read_book(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return [(r["account_id"], r["ticker"], int(r["quantity"])) for r in csv.DictReader(handle)]


BREAKS = """
SELECT coalesce(b.account_id, c.account_id) AS account_id,
       coalesce(b.ticker, c.ticker)         AS ticker,
       coalesce(b.quantity, 0)              AS book_quantity,
       coalesce(c.quantity, 0)              AS custodian_quantity,
       coalesce(c.quantity, 0) - coalesce(b.quantity, 0) AS difference,
       CASE WHEN b.account_id IS NULL THEN 'missing from book'
            WHEN c.account_id IS NULL THEN 'missing at custodian'
            ELSE 'quantity' END              AS kind
FROM book_positions AS b
FULL OUTER JOIN custodian_positions AS c
    ON c.account_id = b.account_id AND c.ticker = b.ticker
WHERE coalesce(c.quantity, 0) <> coalesce(b.quantity, 0)
ORDER BY account_id, ticker
"""


def reconcile(custodian_path, book_path, db_path):
    """Reconcile the custodian's positions with the firm's book. Returns (totals, breaks)."""
    custodian, stated = read_custodian(custodian_path)
    book = read_book(book_path)
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(STAGING)
        with conn:
            conn.executemany("INSERT INTO custodian_positions VALUES (?, ?, ?)", custodian)
            conn.executemany("INSERT INTO book_positions VALUES (?, ?, ?)", book)
        (c_rows, c_qty), = conn.execute("SELECT COUNT(*), coalesce(SUM(quantity), 0) FROM custodian_positions")
        (b_rows, b_qty), = conn.execute("SELECT COUNT(*), coalesce(SUM(quantity), 0) FROM book_positions")
        breaks = pd.read_sql_query(BREAKS, conn)
    finally:
        conn.close()
    totals = {
        "custodian_positions": c_rows,
        "custodian_quantity": c_qty,
        "stated_quantity": stated,
        "book_positions": b_rows,
        "book_quantity": b_qty,
    }
    return totals, breaks


if __name__ == "__main__":
    totals, breaks = reconcile("custodian_positions_2026-10-31.csv", "book_2026-10-30.csv", "recon.db")
    for name, value in totals.items():
        print(f"{name:<22}{value:>14,}")
    print(breaks)
    print("Explained by the breaks:", breaks["difference"].sum())
