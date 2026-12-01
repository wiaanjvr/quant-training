import pandas as pd


def to_wide(prices):
    """Closing prices with one row per date (a sorted DatetimeIndex named date) and one column per ticker."""
    # Convert the dates on a copy, then pivot: dates down the side, tickers across the top, closes inside.
    return prices


def month_end_prices(wide):
    """The last close of every calendar month, labelled with the calendar month-end."""
    return wide


def monthly_returns(month_end):
    """Simple returns from one month-end to the next, as decimals. The first month is dropped."""
    return month_end


def to_long(returns):
    """One row per month and ticker: columns month, ticker, monthly_return, sorted by month then ticker."""
    return returns


# Try the chain here. Run executes this file; Submit assesses the functions.
prices = pd.read_csv("prices.csv")
print(prices.head())
print(prices.shape)
