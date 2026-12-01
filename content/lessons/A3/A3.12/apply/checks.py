import time

import numpy as np
import pandas as pd
import polars as pl

from qcheck import CheckFailed, check, expect

PATH = "transactions.parquet"
_CACHE = {}


def pandas_tx():
    if "pandas" not in _CACHE:
        _CACHE["pandas"] = pd.read_parquet(PATH)
    return _CACHE["pandas"].copy()


def polars_tx():
    if "polars" not in _CACHE:
        _CACHE["polars"] = pl.read_parquet(PATH)
    return _CACHE["polars"]


def reference_fees(frame):
    """Dev's table by an independent route: a pivot of calendar quarters built from year and month."""
    fees = frame[frame["type"] == "FEE"].copy()
    dates = pd.to_datetime(fees["date"])
    fees["quarter"] = dates.dt.year.astype(str) + "Q" + ((dates.dt.month - 1) // 3 + 1).astype(str)
    grouped = fees.groupby(["quarter", "currency"])
    table = pd.DataFrame({
        "fees": (-grouped["amount"].sum()).round(2),
        "accounts": grouped["account_id"].nunique().astype("int64"),
    }).reset_index()
    return table.sort_values(["quarter", "currency"]).reset_index(drop=True)


def call(s, name, *args, what, **kwargs):
    try:
        return s.call(name, *args, **kwargs)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise


def compact_of(s):
    result = call(s, "compact", pandas_tx(), what="compact(frame)")
    if not isinstance(result, pd.DataFrame):
        raise CheckFailed(f"`compact(frame)` should return a pandas DataFrame, but it returned {type(result).__name__}.")
    if list(result.columns) != list(pandas_tx().columns):
        raise CheckFailed(f"`compact(frame)` should keep the columns {list(pandas_tx().columns)}; it has {list(result.columns)}.")
    return result


class Clock:
    """A stand-in for time.perf_counter that only moves when a scripted function says so."""

    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class Scripted:
    """A stand-in for a function being timed: each call 'takes' the next planned duration on the clock."""

    def __init__(self, durations, clock):
        self.durations = list(durations)
        self.clock = clock
        self.calls = 0
        self.args = []

    def __call__(self, *args):
        self.args.append(args)
        self.clock.now += self.durations[min(self.calls, len(self.durations) - 1)]
        self.calls += 1
        return self.calls


def run_benchmark(s, durations, *args, **kwargs):
    """Run the player's benchmark with time.perf_counter replaced by a scripted clock, so timings are exact."""
    benchmark = s.fn("benchmark")
    clock = Clock()
    fn = Scripted(durations, clock)
    saved = {"perf_counter": time.perf_counter}
    saved_ns = {"perf_counter": s.ns["perf_counter"]} if callable(s.ns.get("perf_counter")) else {}
    try:
        for name in saved:
            setattr(time, name, clock)
        for name in saved_ns:
            s.ns[name] = clock
        result = benchmark(fn, *args, **kwargs)
    finally:
        for name, value in saved.items():
            setattr(time, name, value)
        s.ns.update(saved_ns)
    expect.true(
        isinstance(result, dict) and "times" in result and "median" in result,
        "`benchmark(...)` should return a dict with the keys \"times\" and \"median\".",
    )
    return fn, result


@check(
    "frame_sizes: the file measured three ways",
    concept="ds.memory_dtypes",
    feedback="`memory_usage()` without `deep=True` counts only the pointers to each text value, not the "
    "text. Sum the Series that `memory_usage` returns, and use Polars' `estimated_size()`.",
)
def sizes(s):
    got = call(s, "frame_sizes", PATH, what='frame_sizes("transactions.parquet")')
    expect.true(isinstance(got, dict), f"`frame_sizes(\"transactions.parquet\")` should return a dict, not {type(got).__name__}.")
    expected = {
        "pandas_shallow": int(pandas_tx().memory_usage().sum()),
        "pandas_deep": int(pandas_tx().memory_usage(deep=True).sum()),
        "polars": int(polars_tx().estimated_size()),
    }
    expect.true(sorted(got) == sorted(expected), f"The keys should be {sorted(expected)}; they are {sorted(got)}.")
    for key, value in expected.items():
        expect.equal(int(got[key]), value, what=f'frame_sizes("transactions.parquet")["{key}"]')


@check(
    "compact: categories for repeated text, 32 bits where the digits allow, 64 for money",
    concept="ds.memory_dtypes",
    feedback="Each column has a stated dtype: categories for account_id, type, ticker and currency; datetime64 "
    "for date; nullable Int32 for quantity; float32 for price; float64 for amount; transaction_id unchanged.",
)
def compact_dtypes(s):
    result = compact_of(s)
    for column in ["account_id", "type", "ticker", "currency"]:
        expect.true(isinstance(result[column].dtype, pd.CategoricalDtype), f"`{column}` is {result[column].dtype}; it should be category.")
    expect.true(pd.api.types.is_datetime64_any_dtype(result["date"]), f"`date` is {result['date'].dtype}; it should be datetime64.")
    expect.true(str(result["quantity"].dtype) == "Int32", f"`quantity` is {result['quantity'].dtype}; it should be the nullable \"Int32\".")
    expect.true(result["price"].dtype == np.float32, f"`price` is {result['price'].dtype}; it should be float32.")
    expect.true(result["amount"].dtype == np.float64, f"`amount` is {result['amount'].dtype}; money stays float64.")
    expect.true(
        not isinstance(result["transaction_id"].dtype, pd.CategoricalDtype),
        "`transaction_id` is a category. Every value is different, so a category stores them all and adds a code "
        "per row: leave it as it is.",
    )


@check(
    "compact: no value changes, and the frame it was given is untouched",
    category="numerical",
    concept="ds.memory_dtypes",
    feedback="Converting a dtype must not change a value: amounts identical, prices identical once rounded "
    "back to four decimals, quantities, dates and labels the same. Work on a copy (`astype` returns one).",
)
def compact_values(s):
    original = pandas_tx()
    result = s.expect_no_mutation("compact", original)
    expect.true(isinstance(result, pd.DataFrame), f"`compact(frame)` should return a pandas DataFrame, but it returned {type(result).__name__}.")
    expect.true(bool((result["amount"].to_numpy() == original["amount"].to_numpy()).all()), "Some `amount` values changed. Money must stay float64, exactly as it was.")
    prices = result["price"].astype("float64").round(4).to_numpy()
    expect.true(bool(np.array_equal(prices, original["price"].to_numpy(), equal_nan=True)), "Some prices are not recovered by rounding back to four decimals.")
    expect.true(bool((result["quantity"].astype("Float64").fillna(-1).to_numpy() == original["quantity"].fillna(-1).to_numpy()).all()), "Some `quantity` values changed.")
    expect.true(bool((pd.to_datetime(original["date"]).to_numpy() == result["date"].to_numpy()).all()), "Some dates changed.")
    for column in ["account_id", "type", "ticker", "currency"]:
        expect.true(bool(result[column].astype(object).fillna("").eq(original[column].fillna("")).all()), f"Some `{column}` labels changed.")


@check(
    "compact: at most 40% of the original deep size",
    category="efficiency",
    concept="ds.memory_dtypes",
    feedback="Measure with `memory_usage(deep=True)`. The big savings are the repeated text columns as "
    "categories and the dates as datetime64 instead of Python date objects.",
)
def compact_size(s):
    before = int(pandas_tx().memory_usage(deep=True).sum())
    after = int(compact_of(s).memory_usage(deep=True).sum())
    expect.true(after <= 0.40 * before, f"`compact(frame)` takes {after:,} bytes, {after / before:.0%} of the original {before:,}; the target is 40% or less.")


@check(
    "benchmark: warm-up calls are not timed, and exactly `repeats` calls are",
    concept="ds.benchmarking",
    feedback="Call the function `warmup` times without timing it, then `repeats` times with a timer round each "
    "call. Pass the arguments through: `fn(*args)`.",
)
def benchmark_counts(s):
    fn, result = run_benchmark(s, [0.001], "a", 7, repeats=4, warmup=2)
    expect.equal(fn.calls, 6, what="the number of calls benchmark(fn, \"a\", 7, repeats=4, warmup=2) makes")
    expect.equal(len(result["times"]), 4, what='len(benchmark(fn, "a", 7, repeats=4, warmup=2)["times"])')
    expect.true(all(args == ("a", 7) for args in fn.args), "`benchmark` should call `fn(*args)` with the arguments it was given.")


@check(
    "benchmark: the slow first call is left out and the median is reported",
    category="numerical",
    concept="ds.benchmarking",
    feedback="The first call pays one-off costs, which is why it is a warm-up and not a measurement. Of the "
    "timed calls, report the median: the mean is pulled up by one slow run and the minimum is the luckiest.",
)
def benchmark_median(s):
    fn, result = run_benchmark(s, [0.25, 0.010, 0.040, 0.090, 0.020, 0.030], repeats=5, warmup=1)
    times = [float(t) for t in result["times"]]
    expect.true(
        len(times) == 5 and max(times) < 0.2,
        f"The timed calls should take 0.010, 0.040, 0.090, 0.020 and 0.030 seconds; `benchmark` recorded {[round(t, 3) for t in times]}. "
        "Is the warm-up call being timed, or are the timings taken with something other than `time.perf_counter()`?",
    )
    expect.close(float(result["median"]), 0.030, tol=1e-9, what='benchmark(fn, repeats=5, warmup=1)["median"]')


@check(
    "fees_by_quarter matches Dev's pandas table exactly",
    concept="ds.testing_helpers",
    feedback="`fees_by_quarter(polars_tx).to_pandas()` must pass `pd.testing.assert_frame_equal` against "
    "`fees_by_quarter_pandas(pandas_tx)`: the same columns in the same order, quarter labels like \"2026Q3\", "
    "fees positive and rounded to the cent, accounts counted as distinct accounts (Int64), sorted by quarter "
    "then currency.",
)
def matches_pandas(s):
    got = call(s, "fees_by_quarter", polars_tx(), what="fees_by_quarter(polars_tx)")
    if isinstance(got, pl.LazyFrame):
        raise CheckFailed("`fees_by_quarter(polars_tx)` returned a LazyFrame; given a DataFrame it should return a DataFrame.")
    expect.true(isinstance(got, pl.DataFrame), f"`fees_by_quarter(polars_tx)` should return a Polars DataFrame, not {type(got).__name__}.")
    actual = got.to_pandas()
    expected = reference_fees(pandas_tx())
    expect.true(list(actual.columns) == list(expected.columns), f"The columns should be {list(expected.columns)}, in that order; they are {list(actual.columns)}.")
    keys = list(zip(actual["quarter"], actual["currency"]))
    expect.true(keys == sorted(keys), "The rows are not sorted by quarter and then currency. `group_by` keeps no order: `sort` before returning.")
    expect.true(
        str(actual["accounts"].dtype) == "int64",
        f"After `.to_pandas()`, `accounts` is {actual['accounts'].dtype}; Dev's is int64. `n_unique()` returns an unsigned "
        "32-bit count: `cast(pl.Int64)`.",
    )
    try:
        pd.testing.assert_frame_equal(actual, expected, check_exact=True)
    except AssertionError as error:
        detail = [line for line in str(error).strip().splitlines() if line.strip()][:2]
        raise CheckFailed("`assert_frame_equal(fees_by_quarter(polars_tx).to_pandas(), expected)` fails: " + " ".join(detail)[:300]) from None


@check(
    "fees_by_quarter counts accounts, not fees, on a small hand-built ledger",
    category="edge",
    concept="ds.pandas_groupby",
    feedback="`accounts` is the number of different accounts charged, `n_unique()`, not the number of fee rows, "
    "`len()`. Two fees from one account in a quarter is one account.",
)
def hand_built(s):
    ledger = pl.DataFrame({
        "transaction_id": ["X1", "X2", "X3", "X4"],
        "account_id": ["ACC9001", "ACC9001", "ACC9002", "ACC9001"],
        "date": pl.Series(["2025-03-31", "2025-03-31", "2025-06-30", "2025-03-31"]).str.to_date(),
        "type": ["FEE", "FEE", "FEE", "DEPOSIT"],
        "ticker": [None, None, None, None],
        "quantity": pl.Series([None, None, None, None], dtype=pl.Int64),
        "price": pl.Series([None, None, None, None], dtype=pl.Float64),
        "amount": [-1000.0, -250.5, -99.99, 50000.0],
        "currency": ["GBP", "GBP", "USD", "GBP"],
    })
    got = call(s, "fees_by_quarter", ledger, what="fees_by_quarter(ledger)")
    expect.true(isinstance(got, pl.DataFrame), f"`fees_by_quarter(ledger)` should return a Polars DataFrame, not {type(got).__name__}.")
    expect.equal(got.rows(), [("2025Q1", "GBP", 1250.5, 1), ("2025Q2", "USD", 99.99, 1)], what="fees_by_quarter(ledger).rows()")


@check(
    "fees_by_quarter is Polars all the way through",
    category="quality",
    concept="ds.numpy_vectorisation",
    feedback="Express the work as Polars expressions: `filter`, `with_columns`, `group_by().agg()`, `sort`. "
    "Converting to pandas inside, or calling a Python function per row with `map_elements`, gives up "
    "everything Polars is for.",
)
def polars_only(s):
    s.fn("fees_by_quarter")
    for name in ["to_pandas", "map_elements", "apply", "iter_rows", "rows"]:
        expect.true(not s.uses_call(name, within="fees_by_quarter"), f"`fees_by_quarter` calls `{name}`. Keep the whole calculation in Polars expressions.")
    expect.true(not s.uses_loop(within="fees_by_quarter"), "`fees_by_quarter` contains a loop. Polars expressions work on whole columns.")
