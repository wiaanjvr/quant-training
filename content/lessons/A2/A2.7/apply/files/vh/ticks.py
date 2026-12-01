"""Reading the vendor's tick files one trade at a time."""

import csv


def read_ticks(path):
    """Yield one dict per trade in a vendor tick file: timestamp and ticker as text, price as a float, size as an int.

    Nothing is read until the first tick is asked for, and one line is read for each tick after that.
    """
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            yield {
                "timestamp": row["timestamp"],
                "ticker": row["ticker"],
                "price": float(row["price"]),
                "size": int(row["size"]),
            }


def only_ticker(ticks, ticker):
    """Yield, in order, the ticks whose ticker is `ticker`."""
    for tick in ticks:
        if tick["ticker"] == ticker:
            yield tick
