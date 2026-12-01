import numpy as np
import pandas as pd


def daily_returns(wide):
    """Simple daily returns as decimals, first date dropped; a missing price gives a missing return."""
    ...


def rolling_volatility(returns, window=63):
    """Annualised volatility over the trailing `window` days: rolling sample std times sqrt(252)."""
    ...


def growth_of_100(returns):
    """Value of 100 invested at the close before the first return, after each day."""
    ...


def drawdowns(values):
    """Fall from the highest value so far, as a negative decimal (0.0 at a new high)."""
    ...


def risk_table(wide, window=63):
    """One row per ticker: total_return, volatility, latest_volatility, max_drawdown."""
    ...


# Scratch area: the wide table of closes, as you built it in the previous challenge.
prices = pd.read_csv("prices.csv", parse_dates=["date"])
wide = prices.pivot(index="date", columns="ticker", values="close").sort_index()
print(wide.shape)
