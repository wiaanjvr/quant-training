import csv

import numpy as np


def load_feed(path):
    """Read a price feed into (dates, tickers, closes), with np.nan wherever a close is missing."""
    ...


def gaps_per_ticker(closes):
    """The number of missing closes in each column, as integers."""
    ...


def gap_dates(dates, closes):
    """The dates, as a list of text in date order, on which at least one close is missing."""
    ...


def high_low(closes):
    """Each column's highest and lowest close, ignoring gaps; NaN for a column with no closes at all."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
with open("prices_feed_with_gaps.csv", encoding="utf-8", newline="") as handle:
    rows = list(csv.DictReader(handle))
print(len(rows), "rows;", rows[0])
