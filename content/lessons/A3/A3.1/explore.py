# Explore: change the code, run, and look at the output and the Variables panel.
# Nothing here is graded.
import csv

import numpy as np

with open("prices.csv", encoding="utf-8", newline="") as handle:
    rows = list(csv.DictReader(handle))    # one dict of text per line: date, ticker, close, volume

tickers = sorted({row["ticker"] for row in rows})
dates = sorted({row["date"] for row in rows})

flat = np.array([row["close"] or "nan" for row in rows], dtype=float)   # text to float64; a blank close becomes NaN
closes = flat.reshape(len(dates), len(tickers))                # one row per day, one column per ticker

print("dtype:", closes.dtype, "| shape:", closes.shape, "| ndim:", closes.ndim)
print("First day,", dates[0], tickers[:4], closes[0, :4])

ald = closes[:, tickers.index("ALD")]                          # every day of one ticker
print("ALD: first", ald[0], "| last", ald[-1], "| highest", ald.max())

returns = closes[1:] / closes[:-1] - 1                         # every daily return of every ticker
print("Returns shape:", returns.shape, "| ALD's first three:", returns[:3, tickers.index("ALD")])

shares = np.array([300, 1500, 250])                            # share counts: whole numbers
print("shares:", shares, shares.dtype)
