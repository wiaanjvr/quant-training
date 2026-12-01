"""The firm's price loader: a long price file (date, ticker, close) as a days-by-tickers matrix."""

import csv

import numpy as np


def load_prices(path):
    """Read a price file into (dates, tickers, closes), with np.nan wherever a close is missing.

    dates and tickers are sorted lists; closes is a float64 array with one row per date and one column per
    ticker. Each close is placed by its date and ticker, so missing rows and blank closes both become NaN.
    """
    with open(path, encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    dates = sorted({row["date"] for row in rows})
    tickers = sorted({row["ticker"] for row in rows})
    row_of = {date: i for i, date in enumerate(dates)}
    column_of = {ticker: j for j, ticker in enumerate(tickers)}
    closes = np.full((len(dates), len(tickers)), np.nan)
    for row in rows:
        text = row["close"].strip()
        if text:
            closes[row_of[row["date"]], column_of[row["ticker"]]] = float(text)
    return dates, tickers, closes
