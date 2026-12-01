import csv
import sqlite3


def dividend_breaks(db_path, custodian_path, month):
    """Dividends booked in `transactions` for `month` (YYYY-MM) against those the custodian paid.

    Returns [(account_id, ticker, booked, paid)] for every account and ticker whose totals differ by half
    a cent or more, a missing side counting as 0.0, sorted by account and ticker.
    """
    with open(custodian_path, encoding="utf-8", newline="") as handle:
        paid = [(r["account_id"], r["ticker"], float(r["amount"])) for r in csv.DictReader(handle)]
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("CREATE TEMP TABLE paid (account_id TEXT, ticker TEXT, amount REAL)")
        conn.executemany("INSERT INTO paid VALUES (?, ?, ?)", paid)
        rows = conn.execute(
            """
            WITH booked AS (
                SELECT account_id, ticker, SUM(amount) AS amount FROM transactions
                WHERE type = 'DIVIDEND' AND strftime('%Y-%m', date) = ?
                GROUP BY account_id, ticker
            ),
            received AS (
                SELECT account_id, ticker, SUM(amount) AS amount FROM paid GROUP BY account_id, ticker
            )
            SELECT coalesce(b.account_id, r.account_id), coalesce(b.ticker, r.ticker),
                   coalesce(b.amount, 0.0), coalesce(r.amount, 0.0)
            FROM booked AS b FULL OUTER JOIN received AS r
                ON r.account_id = b.account_id AND r.ticker = b.ticker
            WHERE abs(coalesce(b.amount, 0.0) - coalesce(r.amount, 0.0)) >= 0.005
            ORDER BY 1, 2
            """,
            (month,),
        ).fetchall()
    finally:
        conn.close()
    return [(account, ticker, round(booked, 2), round(received, 2)) for account, ticker, booked, received in rows]
