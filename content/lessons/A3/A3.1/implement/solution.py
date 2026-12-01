import csv

import numpy as np


def load_closes(path):
    """Read a long price file into (dates, tickers, closes).

    closes is a float64 array with one row per date and one column per ticker. The file must list every
    ticker on every date, date by date, tickers in alphabetical order, which is how prices.csv is written.
    """
    with open(path, encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    dates = sorted({row["date"] for row in rows})
    tickers = sorted({row["ticker"] for row in rows})
    layout = [(date, ticker) for date in dates for ticker in tickers]
    if [(row["date"], row["ticker"]) for row in rows] != layout:
        raise ValueError(f"{path} does not list every ticker on every date in order, so it cannot be reshaped")
    flat = np.array([row["close"] for row in rows], dtype=float)  # the text of each close, as float64
    return dates, tickers, flat.reshape(len(dates), len(tickers))


def daily_returns(closes):
    """Simple returns against the previous close, as decimals. One row fewer than closes."""
    return closes[1:] / closes[:-1] - 1


def prices_for(ticker, tickers, closes):
    """Every close of one ticker: the column at its position in tickers. Raises ValueError if unknown."""
    return closes[:, tickers.index(ticker)]


def period_returns(closes):
    """Each ticker's simple return from the first row of closes to the last, shape (n,)."""
    return closes[-1] / closes[0] - 1


def up_day_share(returns):
    """For each ticker, the fraction of days with a return above zero, shape (n,)."""
    return (returns > 0).mean(axis=0)


def breadth(returns):
    """For each day, the fraction of tickers with a return above zero, shape (T,)."""
    return (returns > 0).mean(axis=1)


# Try your functions here. Run executes this file; Submit assesses the functions.
dates, tickers, closes = load_closes("prices.csv")
returns = daily_returns(closes)
print("closes", closes.shape, "returns", returns.shape)
print("ALD over the period:", round(float(period_returns(closes)[tickers.index("ALD")]), 4))
print("ALD rose on", round(float(up_day_share(returns)[tickers.index("ALD")]), 3), "of days")
print("Breadth on", dates[1], "was", float(breadth(returns)[0]))
