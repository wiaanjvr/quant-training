# pandas: Series, DataFrames and the index

Amberley Mining is listed twice: in Johannesburg, in rand, and in London, in pounds. One of Lerato
Mabuza's families holds shares on both registers, and Dev values the holding every day from two price
files, one per exchange. He pasted them side by side and added across. On Monday 27 April, Freedom Day,
Johannesburg was shut and London was open, so the Johannesburg file is one row shorter from that point
on. Every later row put a London close beside a different day's Johannesburg close, and the spreadsheet
added them without a murmur. pandas fixes this by matching prices on their **dates**, provided you give
it the dates to match on.

## A Series is values with labels

```python
import pandas as pd

close = pd.Series([183.92, 184.36, 182.90],
                  index=pd.to_datetime(["2026-03-02", "2026-03-03", "2026-03-04"]), name="close")
close * 60_000           # vectorised, as with NumPy: one value per date
close.loc["2026-03-03"]  # 184.36: by label
close.iloc[0]            # 183.92: by position
close.index, close.to_numpy(), close.dtype, close.count()   # labels, bare array, float64, values present
```

A Series is a NumPy array (A3.1) with an **index**: one label per value. The labels travel with the values
through every calculation. `to_numpy()` throws them away. `count()` counts the values that are present.

## A DataFrame is columns that share one index

```python
prices = pd.DataFrame({"london": london, "johannesburg": johannesburg})   # two Series, one table
prices["london"]                         # a column: a Series
prices.loc["2026-04-27"]                 # a row, by label
prices.loc["2026-04-24":"2026-04-30", "london"]   # rows and a column, by label
prices.iloc[0:3, 1]                      # the same idea by position
prices.loc[prices["london"] > 10.0]      # a boolean mask, as in A3.1
prices.set_index("date")                 # make a column the index
```

| | `loc` | `iloc` |
|---|---|---|
| selects by | label (a date, a ticker) | position (0, 1, 2, ...) |
| a slice `a:b` | **includes** `b` | excludes `b`, like a list |

With a `DatetimeIndex`, `loc` accepts date text and slices by date. When the labels are integers, `loc[2]`
means "the label 2" and `iloc[2]` "the third row", which need not be the same row.

## Reading and writing with the right types

Every column has one **dtype**. Check `frame.dtypes` straight after reading, because `read_csv` guesses.

```python
london = pd.read_csv("amberley_london.csv", parse_dates=["date"], index_col="date")["close"]
codes = pd.read_csv("lines.csv", dtype={"sedol": str})       # keep "0841273" as text
broker = pd.read_csv("export.csv", parse_dates=["Trade Date"], dayfirst=True, thousands=",")
broker["Close (GBp)"].astype(float) / 100                    # astype converts a whole column
```

- `parse_dates` makes real dates and `index_col` makes them the index. Without `index_col`, pandas numbers
  the rows 0, 1, 2 and the dates are just another column.
- A code such as a SEDOL is text, not a number: read as a number, `0841273` becomes `841273`. Say so with
  `dtype`.
- `04/06/2026` is 4 June in London and 6 April in New York. `dayfirst=True` settles it. When pandas cannot
  parse a date column at all, it quietly leaves it as text (`object`).
- `"1,054.20"` is text until `thousands=","` tells `read_csv` what the comma is.

`frame.to_csv(path)` writes text, and every type has to be guessed again by the next reader.
`frame.to_parquet(path)` and `pd.read_parquet(path)` keep the types. One wrinkle: the firm's Parquet files
store a date without a time (`date32`), which pandas returns as Python dates in an `object` column, so
convert with `pd.to_datetime` before using it as an index.

## The index is what pandas aligns on

This is the idea the rest of the module rests on. **Arithmetic between two pandas objects matches labels,
not positions.**

```python
a = pd.Series([1.0, 2.0], index=["x", "y"])
b = pd.Series([10.0, 20.0], index=["y", "z"])
a + b          # x: NaN, y: 12.0, z: NaN
```

The result has every label from either side. Where one side has no value, the answer is `NaN`: not a
number, pandas' mark for "nothing here". Applied to dates, `london + johannesburg` pairs each date with the
same date and leaves `NaN` on the days one exchange was closed. That is loud and honest. There are three
quiet ways to undo it:

| What you write | What happens |
|---|---|
| no `index_col` when reading | the index is row numbers, so pandas aligns row 40 with row 40: the spreadsheet's bug, faithfully |
| `.to_numpy()` on either side | labels discarded, positions paired |
| `a.add(b, fill_value=0)` | a closed market is valued at zero |

And `total.sum()` skips `NaN` without a word, so a total over aligned values can be short with no error.

## Deciding which dates count

The index makes the mismatch visible. Deciding what to do about it is your job, and the answer is a
business rule:

```python
london.index.difference(johannesburg.index)        # dates London traded and Johannesburg did not
london.index.intersection(johannesburg.index)      # dates both traded
l, j = london.align(johannesburg, join="inner")    # both, cut to the shared dates
fx.loc[l.index]                                    # rates for exactly those dates
london.reindex(statement_dates)                    # onto another calendar: NaN where no close
london.reindex(statement_dates, method="ffill")    # the close in force: that day's, or the last before
```

`join="inner"` keeps only the days both exchanges traded. `reindex` puts a series onto a calendar you
choose, and `method="ffill"` gives each date the last close on or before it. That is the standard valuation
convention: when an exchange is shut, a holding is valued at its last close. It needs a sorted index, and a
date before the first close still gets `NaN`, because there is nothing earlier to carry.

A professional would add one caution. Aligning by date guarantees that a London price meets the
Johannesburg price **of the same date**; it does not make either price right. Which calendar a statement is
dated on, and what a closed market is worth, are decisions to write down, not defaults to inherit.
