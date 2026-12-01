import pandas as pd

index_level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
sgbe_nav = funds[funds["fund_id"] == "SGBE"].set_index("date")["nav"]


def daily_falls(levels):
    """Boolean Series by date: True where the simple daily return is below zero. The first date is dropped."""
    ...


def conditional(event, given):
    """P(event | given) as a frequency over the days in the two Series."""
    ...


def independence_gap(a, b):
    """P(a and b) - P(a) P(b)."""
    ...


def lift(event, given):
    """P(event | given) / P(event)."""
    ...
