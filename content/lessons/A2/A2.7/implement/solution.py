import csv
from itertools import islice


def read_ticks(path):
    """Yield one dict per trade in the vendor file: timestamp and ticker as text, price as a float, size as an int."""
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


def first_ticks(ticks, count):
    """Return a list of the first `count` ticks, taking no more than `count` from the stream."""
    return list(islice(ticks, count))


def vwap(ticks):
    """Return the volume-weighted average price in price units, or None if no shares traded."""
    traded_value = 0.0
    shares = 0
    for tick in ticks:
        traded_value += tick["price"] * tick["size"]
        shares += tick["size"]
    if shares == 0:
        return None
    return traded_value / shares


# Scratch area: Naledi's question for HLX. One record is in memory at any moment.
hlx_ticks = only_ticker(read_ticks("ticks_sample.csv"), "HLX")
print("HLX VWAP:", round(vwap(hlx_ticks), 4))
