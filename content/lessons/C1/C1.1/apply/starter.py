import csv


def load_closes(path):
    """Dict from ISO date to close (GBP, as printed)."""
    pass


def load_actions(path):
    """List of dicts with keys ex_date, action and value (a float), in file order."""
    pass


def holding_report(closes, actions, shares, start, end):
    """A dict: shares_end, value_start, value_end, dividend_cash, price_return, total_return and line."""
    pass


closes = load_closes("pellow_prices.csv")
actions = load_actions("pellow_actions.csv")
report = holding_report(closes, actions, 4_000, "2025-10-30", "2026-10-30")
print(report)
