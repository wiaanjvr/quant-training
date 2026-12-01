import csv
import math
import statistics


def load_funds(path):
    """fund_id -> the row as a dict, ongoing_charge as a float, in file order."""
    pass


def load_prices(path):
    """fund_id -> {date: (nav, market_price or None)}."""
    pass


def load_index(path):
    """date -> index level."""
    pass


def review(funds, prices, index, start, end):
    """One dict per fund: returns, premiums and, for index trackers, tracking figures."""
    pass


funds = load_funds("funds.csv")
prices = load_prices("fund_prices.csv")
index = load_index("index.csv")
print(review(funds, prices, index, "2025-10-30", "2026-10-30"))
