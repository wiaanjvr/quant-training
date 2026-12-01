# Explore: change things, run, look at the output and the Variables panel.
# Nothing here is graded.
import csv
import tracemalloc
from itertools import groupby, islice


def read_ticks(path):
    """Yield one tick per line of the vendor file. Nothing is read until somebody asks."""
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            yield {
                "timestamp": row["timestamp"],
                "ticker": row["ticker"],
                "price": float(row["price"]),
                "size": int(row["size"]),
            }


def peak_kb(task):
    """Run task() and return the most memory it held at any one moment, in kilobytes."""
    tracemalloc.start()
    task()
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return peak / 1024


# 1. A generator is an iterator, so you can drive it by hand.
stream = read_ticks("ticks_sample.csv")
print("stream is a", type(stream).__name__)
print("first tick:", next(stream))


# 2. The eager way to add up the shares traded: build every record, then sum.
def total_eager():
    records = list(read_ticks("ticks_sample.csv"))
    return sum([record["size"] for record in records])


peak_eager = peak_kb(total_eager)
print(f"eager: {total_eager():,} shares traded, peak memory {peak_eager:,.0f} KB")


# 3. groupby merges neighbours, and only neighbours.
tickers = [tick["ticker"] for tick in islice(read_ticks("ticks_sample.csv"), 300)]
print("first twelve tickers:", tickers[:12])
first_key, first_group = next(groupby(tickers))
print("first group:", first_key, list(first_group))
