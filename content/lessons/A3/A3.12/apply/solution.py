import statistics
import time

import pandas as pd
import polars as pl


def fees_by_quarter_pandas(frame):
    """Dev's version: fees charged per quarter and currency, positive, with the number of accounts charged."""
    fees = frame[frame["type"] == "FEE"].copy()
    fees["quarter"] = pd.to_datetime(fees["date"]).dt.to_period("Q").astype(str)
    table = (
        fees.groupby(["quarter", "currency"])
        .agg(fees=("amount", "sum"), accounts=("account_id", "nunique"))
        .reset_index()
    )
    table["fees"] = (-table["fees"]).round(2)
    return table.sort_values(["quarter", "currency"]).reset_index(drop=True)


def frame_sizes(path):
    """Bytes the file occupies in pandas (shallow and deep) and in Polars."""
    pandas_frame = pd.read_parquet(path)
    return {
        "pandas_shallow": int(pandas_frame.memory_usage().sum()),
        "pandas_deep": int(pandas_frame.memory_usage(deep=True).sum()),
        "polars": int(pl.read_parquet(path).estimated_size()),
    }


def compact(frame):
    """A cheaper copy: categories for repeated text, 32 bits where the digits allow, 64 bits for money."""
    smaller = frame.astype({
        "account_id": "category",
        "type": "category",
        "ticker": "category",
        "currency": "category",
        "quantity": "Int32",
        "price": "float32",
    })
    smaller["date"] = pd.to_datetime(smaller["date"])
    return smaller


def benchmark(fn, *args, repeats=5, warmup=1):
    """Median wall time of fn(*args) over `repeats` timed calls, after `warmup` untimed ones."""
    for _ in range(warmup):
        fn(*args)
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn(*args)
        times.append(time.perf_counter() - start)
    return {"times": times, "median": statistics.median(times)}


def fees_by_quarter(transactions):
    """Fees charged per quarter and currency, in Polars, matching fees_by_quarter_pandas."""
    return (
        transactions.filter(pl.col("type") == "FEE")
        .with_columns(pl.format("{}Q{}", pl.col("date").dt.year(), pl.col("date").dt.quarter()).alias("quarter"))
        .group_by("quarter", "currency")
        .agg(
            (-pl.col("amount").sum()).round(2).alias("fees"),
            pl.col("account_id").n_unique().cast(pl.Int64).alias("accounts"),
        )
        .sort("quarter", "currency")
    )


# Scratch area: Dev's numbers.
print(frame_sizes("transactions.parquet"))
pandas_tx = pd.read_parquet("transactions.parquet")
polars_tx = pl.read_parquet("transactions.parquet")
smaller = compact(pandas_tx)
print("compact:", smaller.memory_usage(deep=True).sum(), "bytes")

pd.testing.assert_frame_equal(fees_by_quarter(polars_tx).to_pandas(), fees_by_quarter_pandas(pandas_tx))
print("Same table from both.")
with_pandas = benchmark(fees_by_quarter_pandas, pandas_tx, repeats=7)
with_polars = benchmark(fees_by_quarter, polars_tx, repeats=7)
for name, result in [("pandas", with_pandas), ("Polars", with_polars)]:
    times = [round(t * 1000, 2) for t in result["times"]]
    print(f"{name}: median {result['median'] * 1000:.2f} ms, runs {times}")
