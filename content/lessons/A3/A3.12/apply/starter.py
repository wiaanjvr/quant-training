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
    ...


def compact(frame):
    """A cheaper copy: categories for repeated text, 32 bits where the digits allow, 64 bits for money."""
    ...


def benchmark(fn, *args, repeats=5, warmup=1):
    """Median wall time of fn(*args) over `repeats` timed calls, after `warmup` untimed ones."""
    ...


def fees_by_quarter(transactions):
    """Fees charged per quarter and currency, in Polars, matching fees_by_quarter_pandas."""
    ...


# Scratch area: Dev's numbers.
pandas_tx = pd.read_parquet("transactions.parquet")
polars_tx = pl.read_parquet("transactions.parquet")
print(fees_by_quarter_pandas(pandas_tx).head())
