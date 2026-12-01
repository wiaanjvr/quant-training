import pandas as pd

# Tobias's analysis, rebuilt as functions. Each one must depend only on its arguments, change none of
# them, and return something new. Replace each placeholder body.


def window_closes(prices, tickers, start, end):
    """Closing prices from `start` to `end` inclusive: one row per date (oldest first), one column per
    ticker in the order given. `prices` is the long table, one row per date and ticker."""
    return None


def daily_returns(closes):
    """Simple daily returns of each column, as decimals. The first date has no previous close and is dropped."""
    return None


def portfolio_returns(returns, weights):
    """Daily return of a portfolio rebalanced every day to `weights` (ticker -> weight): the weighted sum
    of the tickers' returns, as a Series indexed by date. Neither argument is changed."""
    return None


def growth_of_100(portfolio):
    """The value of 100 invested at the start, after each day's return."""
    return None


def committee_chart_data(prices, weights, start, end):
    """The analysis, every step in order: long price table in, growth-of-100 series out."""
    return None


prices = pd.read_csv("prices.csv", parse_dates=["date"])
WEIGHTS = {"ALD": 0.30, "NGB": 0.25, "FEL": 0.25, "KSC": 0.20}
growth = committee_chart_data(prices, WEIGHTS, "2026-06-30", "2026-09-30")
print(growth)
