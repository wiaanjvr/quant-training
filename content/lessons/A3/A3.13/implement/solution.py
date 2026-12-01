import pandas as pd

# Tobias's analysis, rebuilt as functions. Each one depends only on its arguments, changes none of them,
# and returns something new, so running it twice, or in a fresh session, gives the same answer.


def window_closes(prices, tickers, start, end):
    """Closing prices from `start` to `end` inclusive: one row per date (oldest first), one column per
    ticker in the order given. `prices` is the long table, one row per date and ticker."""
    tickers = list(tickers)
    rows = prices[prices["ticker"].isin(tickers)]
    closes = rows.pivot(index="date", columns="ticker", values="close").sort_index()
    return closes.loc[start:end, tickers]


def daily_returns(closes):
    """Simple daily returns of each column, as decimals. The first date has no previous close and is dropped."""
    return closes.pct_change().iloc[1:]


def portfolio_returns(returns, weights):
    """Daily return of a portfolio rebalanced every day to `weights` (ticker -> weight): the weighted sum
    of the tickers' returns, as a Series indexed by date. Neither argument is changed."""
    return (returns[list(weights)] * pd.Series(weights)).sum(axis=1)


def growth_of_100(portfolio):
    """The value of 100 invested at the start, after each day's return."""
    return 100 * (1 + portfolio).cumprod()


def committee_chart_data(prices, weights, start, end):
    """The analysis, every step in order: long price table in, growth-of-100 series out."""
    closes = window_closes(prices, list(weights), start, end)
    returns = daily_returns(closes)
    portfolio = portfolio_returns(returns, weights)
    return growth_of_100(portfolio)


prices = pd.read_csv("prices.csv", parse_dates=["date"])
WEIGHTS = {"ALD": 0.30, "NGB": 0.25, "FEL": 0.25, "KSC": 0.20}
growth = committee_chart_data(prices, WEIGHTS, "2026-06-30", "2026-09-30")
print(growth.tail(3).round(2))
print("Run it again:", committee_chart_data(prices, WEIGHTS, "2026-06-30", "2026-09-30").equals(growth))
