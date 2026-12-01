# Explore: change the code, run, read the output. Nothing here is graded.
import statistics
import time

import pandas as pd
import polars as pl

pandas_tx = pd.read_parquet("transactions.parquet")
polars_tx = pl.read_parquet("transactions.parquet")

print("pandas, shallow:", pandas_tx.memory_usage().sum(), "bytes")
print("pandas, deep:   ", pandas_tx.memory_usage(deep=True).sum(), "bytes")
print("Polars:         ", polars_tx.estimated_size(), "bytes")


def fees_pandas(frame):
    """Fees charged in each currency, positive, with pandas."""
    fees = frame[frame["type"] == "FEE"]
    return (-fees.groupby("currency")["amount"].sum()).round(2)


def fees_polars(frame):
    """The same table with Polars."""
    return (
        frame.filter(pl.col("type") == "FEE")
        .group_by("currency")
        .agg((-pl.col("amount").sum()).round(2).alias("amount"))
        .sort("currency")
    )


# One run each, timed with a stopwatch.
start = time.perf_counter()
by_pandas = fees_pandas(pandas_tx)
print("pandas:", round((time.perf_counter() - start) * 1000, 2), "ms")

start = time.perf_counter()
by_polars = fees_polars(polars_tx)
print("Polars:", round((time.perf_counter() - start) * 1000, 2), "ms")

print(by_polars)
