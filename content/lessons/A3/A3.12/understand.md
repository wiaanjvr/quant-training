# Polars and efficient computation at scale

Every quarter the firm charges each account a quarter of its annual fee on the account's value. Dev's pandas
script for it values every account on every business day for every share it might hold, then keeps the
twelve quarter-end days: 72 accounts × 783 days × 60 shares is 3.4 million rows, each carrying two text
labels stored as separate Python objects. That is several hundred megabytes before the first merge copies
it, and on the office machine, with the full history, the script runs out of memory.

Be honest about the cure before reaching for a new library. Most of it is **not building what you do not
need**: the fee needs values on 12 dates, not 783. The rest is how the data is stored and how the work is
run, which is where Polars helps.

## Polars in five verbs

Polars is a DataFrame library written in Rust, built on the Arrow memory format. You describe work with
**expressions**: `pl.col("amount")` is not a column of numbers but a recipe for one, which Polars runs
when a **context** asks for it.

```python
import polars as pl

tx = pl.read_parquet("transactions.parquet")

tx.select("account_id", "amount")                              # choose or compute columns
tx.with_columns((-pl.col("amount")).alias("charged"))          # add or replace columns
tx.filter(pl.col("type") == "FEE")                             # keep rows
tx.group_by("currency").agg(pl.col("amount").sum(), pl.len())  # split, apply, combine
tx.join(accounts, on="account_id", how="left")                 # as pandas' merge
```

| pandas | Polars |
|---|---|
| `df[df["type"] == "FEE"]` | `df.filter(pl.col("type") == "FEE")` |
| `df.assign(x=...)` | `df.with_columns(x=...)` |
| `df.groupby(k)["a"].sum()` | `df.group_by(k).agg(pl.col("a").sum())` |
| `df.groupby(k)["a"].transform("cumsum")` | `pl.col("a").cum_sum().over(k)` |
| `np.where(c, a, b)` | `pl.when(c).then(a).otherwise(b)` |

There is no index: rows are identified by their columns, and `group_by` does not promise an order, so
**sort before you compare or report**. `.over("account_id")` computes an expression within each group but
keeps every row, which is how a running cash balance per account becomes one line:

```python
cash = pl.col("amount").cum_sum().over("account_id")   # rows sorted by transaction_id first
```

## Lazy frames: say everything, then run it once

```python
plan = (
    pl.scan_parquet("transactions.parquet")       # nothing is read yet
    .filter(pl.col("type") == "FEE")
    .select("account_id", "date", "amount")
)
print(plan.explain())     # ... PROJECT 3/9 COLUMNS  SELECTION: col("type") == "FEE"
fees = plan.collect()     # now it runs
```

A `LazyFrame` is a query plan. Because Polars sees the whole plan before running it, the optimiser
**pushes the projection down** (read three columns of nine from the file) and **pushes the filter down**
(drop non-fee rows while scanning), and it never materialises intermediate tables you did not ask to see.
`collect()` returns a `DataFrame`; `.lazy()` turns a DataFrame back into a plan.

## Why expressions run in parallel

An expression says what to compute for a whole column, with no Python in the loop. Expressions inside one
`select` or `with_columns` are independent of each other, so the engine runs them on different cores, and a
long column is split into chunks processed side by side. The one way to throw this away is to hand Polars a
Python function to call on every row (`map_elements`): it then runs one row at a time, in Python, holding the
interpreter's lock. The same rule you learned for NumPy applies: describe the whole computation, do not loop.

## Memory and dtypes

Measure before you optimise. For the 6,166 rows of `transactions.parquet`:

| | Bytes |
|---|---|
| pandas, `df.memory_usage().sum()` | 444,084 |
| pandas, `df.memory_usage(deep=True).sum()` | 2,013,714 |
| pandas, text columns as `category` | 776,958 |
| Polars, `df.estimated_size()` | 323,853 |

The shallow pandas figure counts only the pointers to text, not the text: always pass `deep=True`. In pandas
each text value is a separate Python object, so a column like `account_id` with 72 distinct values repeated
6,166 times is a good candidate for `category`: each value is stored once and the rows hold small integer
codes. A column of unique values, such as `transaction_id`, grows: it still stores every value, plus a code
for each row. Polars stores text compactly
already; its `Categorical` uses four bytes a row and can even be larger than a short text column, while
`pl.Enum` (a fixed list of values) uses one. Measure; do not assume.

Numbers have a precision cost:

| dtype | Bytes | Significant digits | Fine for |
|---|---|---|---|
| `Float64` | 8 | about 16 | money, sums, anything that must reconcile |
| `Float32` | 4 | about 7 | storing prices and charting, if rounded back when read |

A rand account worth 503,832,611.27 stored as `Float32` becomes 503,832,608.0. Recompute the firm's 797
quarterly fees with prices in `Float32` and 13 come out a cent wrong; with the cash amounts in `Float32`
instead, 6 do. A cent is small, and it is exactly the difference that makes a reconciliation fail: halving
memory is not worth a fee you cannot defend.

## Benchmarking honestly

```python
import statistics
import time

def benchmark(fn, *args, repeats=7, warmup=1):
    for _ in range(warmup):
        fn(*args)                       # first runs pay for imports, caches, thread start-up
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn(*args)
        times.append(time.perf_counter() - start)
    return statistics.median(times)     # robust to the run your laptop spent on something else
```

A fair comparison times **the same work**: the same input, the same output (check that the results are
equal before you compare speeds), including any conversion the real job needs. Warm up, repeat, report the
median and the spread. On a few thousand rows, fixed overheads dominate and either library may win by a few
milliseconds; that tells you nothing about forty million rows. Measure at the scale you care about.

## The caveat

A fast query is not a right query. Before any timing, the Polars fee run has to reproduce every fee the firm
charged, to the cent, and agree with the pandas version it replaces. Speed is worth having only once the
number is right.
