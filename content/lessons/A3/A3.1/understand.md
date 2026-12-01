# NumPy arrays: prices as vectors

The screener held one price per company. Research now wants three years of daily closes for all sixty
names: 783 days of 60 closes, 46,980 numbers. A list of lists can hold them, but every question becomes a
loop inside a loop, and nothing stops you from mixing up which index is the day and which is the ticker.
NumPy's **array** is the tool for this: one block of numbers of one type, with a shape, and arithmetic that
applies to every element at once.

```python
import numpy as np
```

## Arrays are not lists

```python
closes = [66.43, 67.10, 68.40]
closes * 2              # [66.43, 67.1, 68.4, 66.43, 67.1, 68.4]: the list, repeated
prices = np.array(closes)
prices * 2              # array([132.86, 134.2, 136.8]): every element doubled
prices / prices[0]      # every close relative to the first
```

| | list | NumPy array |
|---|---|---|
| holds | anything, mixed | one type, the `dtype` |
| `+`, `*` | joins, repeats | arithmetic on every element |
| size | grows with `append` | fixed when created |
| loops | yours, in Python | inside NumPy, in compiled code |

## dtype: what the numbers are

```python
prices = np.array([66.43, 10.59, 114.59])   # float64: prices are measurements
shares = np.array([400, 1500, 250])          # int64: share counts are whole numbers
```

The dtype is fixed when the array is created, and every value put into it later is converted to it:

```python
shares[0] = 400.9        # stored as 400: the fraction is discarded without a warning
shares[1] = np.nan       # ValueError: an integer array cannot hold "missing"
```

Text is a dtype too. Values read with `csv` are strings, and `np.array(["66.43", "10.59"])` is an array of
text on which arithmetic fails. Say what you want when you build it, `np.array(texts, dtype=float)`, or
convert with `.astype(float)`. The rule for this firm: prices and returns are `float64`; share counts are
integers only while nothing fractional or missing has to be stored in them.

## Creating arrays and reading their shape

```python
np.zeros(3)                  # array([0., 0., 0.])
np.full((2, 3), np.nan)      # 2 rows, 3 columns, every cell NaN (a float)
np.arange(6.0)               # array([0., 1., 2., 3., 4., 5.])
grid = np.arange(6.0).reshape(2, 3)   # the same six numbers as 2 rows of 3
grid.shape, grid.ndim, grid.size, len(grid)   # (2, 3) 2 6 2
```

`reshape` re-reads the same numbers in a new shape. It needs the count to fit exactly, and it trusts that
the numbers are already in the right order.

The price matrix has **one row per day and one column per ticker**: `closes.shape` is `(783, 60)` and
`closes[t, j]` is the close of ticker `j` on day `t`.

## Indexing and slicing

```python
closes[0, 0]          # the first day's close of the first ticker
closes[-1]            # the last day: one close per ticker, shape (60,)
closes[:, 1]          # every day of the second ticker, shape (783,)
closes[-5:]           # the last five days, shape (5, 60)
```

The simple return from A1.1, for every day and every ticker at once:

$$R_t = \frac{P_t}{P_{t-1}} - 1$$

```python
returns = closes[1:] / closes[:-1] - 1    # shape (782, 60)
```

`closes[1:]` is every day but the first and `closes[:-1]` every day but the last. Laid one over the other,
each close sits on top of the close before it, so the division is $P_t / P_{t-1}$ everywhere. There is one
row fewer, because the first day has no previous close.

### A slice is a view

Slicing a list copies it. Slicing an array does not: it returns a **view** of the same memory.

```python
recent = closes[-5:]
recent[:] = 0.0                  # the last five rows of closes are now zero as well
safe = closes[-5:].copy()        # a separate array; changing it changes nothing else
```

Views make slicing a large array cost nothing. The danger is a function that tidies a slice of the data it
was given and, without meaning to, rewrites the caller's prices. `closes[:]` is a view too, not the copy it
would be for a list. Call `.copy()` before modifying anything you were handed.

## Boolean masks and fancy indexing

A comparison works element by element and gives an array of `True` and `False`, a **mask**:

```python
ald = closes[:, 1]
up = ald[1:] > ald[:-1]      # True on each day ALD closed higher
up.sum()                     # how many days: True counts as 1
up.mean()                    # the fraction of days
ald[ald > 70]                # only the closes above 70 (a new, shorter array)
names = np.array(tickers)
names[closes[-1] > 100]      # the tickers whose last close is above 100
```

Combine masks with `&` (and), `|` (or) and `~` (not), with brackets round each comparison:
`(ald > 60) & (ald < 70)`. Text arrays compare too, and ISO dates sort like the dates they name, so
`(days >= "2026-01-01") & (days <= "2026-03-31")` with `days = np.array(dates)` selects a quarter.

**Fancy indexing** selects with a list of positions: `closes[:, [0, 5, 7]]` is three columns.
`np.argmax(ald)` is the position of the highest close, so `dates[np.argmax(ald)]` is its date;
`np.argmin` and `np.argsort` work the same way. Masks and fancy indexes return **copies**, not views. In the
other direction, `closes[closes <= 0] = np.nan` assigns through a mask and changes `closes` itself.

## Aggregating along an axis

| Call | Collapses | Result | Meaning |
|---|---|---|---|
| `closes.max()` | everything | one number | the highest close of anything |
| `closes.max(axis=0)` | the days | shape `(60,)` | each ticker's highest close |
| `closes.max(axis=1)` | the tickers | shape `(783,)` | each day's highest close across tickers |

**The axis you name is the one that disappears.** The same holds for `sum`, `mean`, `min`, `std`, `any`
and `all`. Mind the units: these sixty shares trade in four currencies, so an average *price* across
tickers means nothing, while an average *return* across them is fine, because a return has no currency.

## Missing values: NaN

A gap in a float array is `np.nan`, "not a number", and it spreads:

```python
x = np.array([35.25, np.nan, 35.59])
x.mean()            # nan: one gap poisons the result
np.nanmean(x)       # 35.42: the gap is left out
np.isnan(x)         # array([False,  True, False])
np.nan == np.nan    # False, so test for gaps with np.isnan, never with ==
x > 0               # array([ True, False,  True]): any comparison with NaN is False
```

`np.nanmean`, `np.nansum`, `np.nanmax` and `np.nanmin` skip the gaps; each also takes `axis`.

## What a professional adds

`np.nanmean` answers a different question from `mean`: the average over the days that arrived. A figure
with its gaps quietly skipped looks exactly as clean as a complete one, so count the gaps and report them
beside it. And a value that arrived is not necessarily a value that is right: NumPy will take the maximum
of a mistyped price as faithfully as of a true one. Floats are still floats, too: compare results with
`np.isclose`, never with `==`.
