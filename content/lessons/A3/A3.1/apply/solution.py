import csv

import numpy as np


def load_feed(path):
    """Read a price feed into (dates, tickers, closes), with np.nan wherever a close is missing.

    dates and tickers are sorted lists; closes has one row per date and one column per ticker. Each close
    is placed by its date and ticker, so the order of the rows in the file does not matter.
    """
    with open(path, encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    dates = sorted({row["date"] for row in rows})
    tickers = sorted({row["ticker"] for row in rows})
    row_of = {date: i for i, date in enumerate(dates)}
    column_of = {ticker: j for j, ticker in enumerate(tickers)}
    closes = np.full((len(dates), len(tickers)), np.nan)  # every cell is a gap until a close arrives
    for row in rows:
        text = row["close"].strip()
        if text:  # a blank close stays a gap
            closes[row_of[row["date"]], column_of[row["ticker"]]] = float(text)
    return dates, tickers, closes


def gaps_per_ticker(closes):
    """The number of missing closes in each column, as integers."""
    return np.isnan(closes).sum(axis=0)


def gap_dates(dates, closes):
    """The dates, as a list of text in date order, on which at least one close is missing."""
    holes = np.isnan(closes).any(axis=1)
    return np.array(dates)[holes].tolist()


def high_low(closes):
    """Each column's highest and lowest close, ignoring gaps; NaN for a column with no closes at all."""
    return np.nanmax(closes, axis=0), np.nanmin(closes, axis=0)


# Try your functions here. Run executes this file; Submit assesses the functions.
dates, tickers, closes = load_feed("prices_feed_with_gaps.csv")
print(closes.shape, "with", int(np.isnan(closes).sum()), "gaps")
print(dict(zip(tickers, gaps_per_ticker(closes).tolist())))
print("Days with a hole:", len(gap_dates(dates, closes)))
highs, lows = high_low(closes)
for ticker, high, low in zip(tickers, highs, lows):
    print(f"{ticker:<5}{high:>10,.2f}{low:>10,.2f}")
