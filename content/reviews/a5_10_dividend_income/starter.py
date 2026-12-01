import csv
import sqlite3


def dividend_breaks(db_path, custodian_path, month):
    """Dividends booked in `transactions` for `month` (YYYY-MM) against those the custodian paid.

    Returns [(account_id, ticker, booked, paid)] for every account and ticker whose totals differ by half
    a cent or more, a missing side counting as 0.0, sorted by account and ticker.
    """
    ...


print(dividend_breaks("firm.db", "custodian_dividends_2026-06.csv", "2026-06"))
