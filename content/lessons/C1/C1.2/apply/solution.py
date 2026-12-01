import csv
from datetime import date, timedelta

CYCLES = {"share": 1, "etf": 1, "fund": 3}
OPENING_CASH = 41_250.00  # USD, settled, at the close on Friday 13 November 2026
PAYMENTS = {"2026-11-23": -150_000.00}  # the Whitlocks' withdrawal


def add_business_days(day, n):
    """The ISO date n business days (Monday to Friday) after day."""
    current = date.fromisoformat(day)
    if current.weekday() >= 5:
        raise ValueError(f"trade dates must be business days, got {day}")
    if n < 0:
        raise ValueError(f"the number of business days must be zero or more, got {n}")
    counted = 0
    while counted < n:
        current += timedelta(days=1)
        if current.weekday() < 5:
            counted += 1
    return current.isoformat()


def settlement_date(trade_date, instrument, cycles):
    """The ISO settlement date of a trade, from the instrument's cycle in cycles."""
    if instrument not in cycles:
        raise ValueError(f"no settlement cycle for instrument {instrument!r}")
    return add_business_days(trade_date, cycles[instrument])


def load_blotter(path):
    """The blotter's rows as dicts, in file order; quantity and price as floats."""
    with open(path, newline="", encoding="utf-8") as handle:
        trades = []
        for row in csv.DictReader(handle):
            row["quantity"] = float(row["quantity"])
            row["price"] = float(row["price"])
            trades.append(row)
    return trades


def cash_movements(trades, cycles):
    """One dict per trade: trade_id, trade_date, settles and a signed USD amount."""
    movements = []
    for trade in trades:
        amount = trade["quantity"] * trade["price"]
        if trade["side"] == "BUY":
            amount = -amount
        movements.append({
            "trade_id": trade["trade_id"],
            "trade_date": trade["trade_date"],
            "settles": settlement_date(trade["trade_date"], trade["instrument"], cycles),
            "amount": amount,
        })
    return movements


def cash_on(movements, opening_cash, payments, on_date, view="settled"):
    """Cash at the end of on_date in the settled view or the trade-date view."""
    if view == "settled":
        key = "settles"
    elif view == "trade":
        key = "trade_date"
    else:
        raise ValueError(f"view must be 'settled' or 'trade', got {view!r}")
    paid = sum(amount for day, amount in payments.items() if day <= on_date)
    moved = sum(m["amount"] for m in movements if m[key] <= on_date)
    return opening_cash + paid + moved


def forecast(movements, opening_cash, payments, start, end):
    """One row per business day from start to end: date, trade_view and settled_view."""
    rows = []
    day = start
    while day <= end:
        rows.append({
            "date": day,
            "trade_view": cash_on(movements, opening_cash, payments, day, "trade"),
            "settled_view": cash_on(movements, opening_cash, payments, day, "settled"),
        })
        day = add_business_days(day, 1)
    return rows


def shortfalls(rows):
    """(date, settled_view) for every forecast row whose settled view is below zero."""
    return [(row["date"], row["settled_view"]) for row in rows if row["settled_view"] < 0]


trades = load_blotter("whitlock_blotter.csv")
movements = cash_movements(trades, CYCLES)
rows = forecast(movements, OPENING_CASH, PAYMENTS, "2026-11-13", "2026-11-25")
for row in rows:
    print(f"{row['date']}  trade view USD {row['trade_view']:>12,.2f}  settled USD {row['settled_view']:>12,.2f}")
print(shortfalls(rows))
