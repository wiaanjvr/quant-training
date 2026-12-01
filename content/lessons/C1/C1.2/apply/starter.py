import csv
from datetime import date, timedelta

CYCLES = {"share": 1, "etf": 1, "fund": 3}
OPENING_CASH = 41_250.00  # USD, settled, at the close on Friday 13 November 2026
PAYMENTS = {"2026-11-23": -150_000.00}  # the Whitlocks' withdrawal


# Paste add_business_days and settlement_date from your Implement here.


def load_blotter(path):
    """The blotter's rows as dicts, in file order; quantity and price as floats."""
    pass


def cash_movements(trades, cycles):
    """One dict per trade: trade_id, trade_date, settles and a signed USD amount."""
    pass


def cash_on(movements, opening_cash, payments, on_date, view="settled"):
    """Cash at the end of on_date in the settled view or the trade-date view."""
    pass


def forecast(movements, opening_cash, payments, start, end):
    """One row per business day from start to end: date, trade_view and settled_view."""
    pass


def shortfalls(rows):
    """(date, settled_view) for every forecast row whose settled view is below zero."""
    pass


trades = load_blotter("whitlock_blotter.csv")
movements = cash_movements(trades, CYCLES)
rows = forecast(movements, OPENING_CASH, PAYMENTS, "2026-11-13", "2026-11-25")
print(rows)
print(shortfalls(rows))
