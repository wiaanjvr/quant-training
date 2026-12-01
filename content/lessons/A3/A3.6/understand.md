# Missing data and cleaning: what an empty cell means

Sable Therapeutics was suspended for three weeks while the market waited for a trial result, and the price
feed simply stopped sending it. One analyst carried its last price forward; another dropped the dates with
gaps. Their volatility figures for the same portfolio differ by a third. Neither made an arithmetic error.
They made different **assumptions about an empty cell**, and every way of handling missing data is one.

## Three ways to say "nothing"

| Marker | What it is | Where you meet it |
|---|---|---|
| `np.nan` | a float that means "not a number" | float columns: prices, returns |
| `None` | Python's "no value" | object columns; becomes `NaN` in a float column |
| `pd.NA` | pandas' missing marker for nullable types | `"Int64"`, `"string"`, `"boolean"` columns |

```python
s = pd.Series([1, None, 3])      # dtype float64: NaN is a float, so the integers became floats
s.isna().sum()                    # 1
np.nan == np.nan                  # False: NaN equals nothing, not even itself
pd.Series([1, None], dtype="Int64")   # 1, <NA>: integers kept, the gap marked
```

Never test for a gap with `==`. `isna()` and `notna()` recognise all three markers.

Two defaults decide more than they appear to. `read_csv` treats `""`, `"NA"`, `"N/A"`, `"n/a"`,
`"null"` and a dozen others as missing, so a company whose ticker really is `NA` vanishes on reading
(`keep_default_na=False` with your own `na_values` takes control). And `sum`, `mean` and `prod` **skip**
missing values: a column of 607 market values with four gaps sums without complaint to a total that is
short by four positions.

## Patterns of missingness

Count the gaps before deciding anything, and look at their shape:

- **A missing row versus an empty cell.** In a long file a row that never arrived cannot be counted. Pivot
  the file and reindex it to the full calendar (`pd.bdate_range`), and every absent (date, ticker) pair
  becomes a visible `NaN`.
- **Scattered or in a run.** One lost day here and there is a delivery glitch. Fifteen consecutive days in
  one share is an event: a suspension, a delisting, a feed that broke.
- **Disguised.** A price repeated five days running, a zero where a number belongs, a placeholder such as
  `999`: the cell is filled, and the information is still missing.

Runs are measured with one idiom: flag the cells, give every run its own number with `(~flag).cumsum()`,
and group the flags by that number.

```python
flag = table["SBT"].isna()
run_id = (~flag).cumsum()
longest_gap = flag.groupby(run_id).sum().max()
```

## Drop, fill or flag

| Choice | It assumes | What it does to the statistics |
|---|---|---|
| `dropna()` | the missing rows are like the rest | fewer observations; in a time series the next return silently spans the gap |
| `fillna(mean)` | the gap was typical | pulls values towards the centre: variance shrinks |
| `ffill()` | nothing changed since the last observation | zero returns during the gap, the whole move on the day prices return |
| `bfill()`, `interpolate()` | the future was known | uses a price nobody had on the day: look-ahead |
| keep `NaN` and flag it | nothing | the gap stays visible and every later step must face it |

`ffill(limit=2)` carries a value into at most two missing days after a real one. For a suspended share,
carrying the last traded price forward is what the custodian does: it is the only price at which the share
was last known to change hands. It still understates the share's risk during the gap, because fifteen
returns of zero are not fifteen calm days, they are fifteen days of no information.

Two rules hold whatever you choose. **Prefer a second source to a guess**: a missing custodian price is best
filled from the firm's own closing price. And **record every fill**. The cells that were missing before and
are not after are exactly the audit:

```python
filled = table.ffill(limit=2)
was_filled = table.isna() & filled.notna()
audit = filled.where(was_filled).stack()     # one row per filled cell
```

## Cleaning text columns

The custodian's statement shows the usual faults, each with a standard remedy:

```python
raw = pd.read_csv(path, skiprows=2, thousands=",")       # preamble lines; "1,500" read as 1500
raw["Ticker"] = raw["Ticker"].str.strip().str.upper()     # " yrp" -> "YRP"
raw["Price Date"] = pd.to_datetime(raw["Price Date"], format="%d/%m/%Y")
raw = raw.drop_duplicates()                               # rows identical in every column
```

A corporate action is a cleaning problem too. After a two-for-one split each new share is worth half an
old one, so a feed that never adjusted its history shows a fall of 50% on the split date. Divide the
closes before the split by the ratio (`table.loc[table.index < split_date, ticker] / 2`) and every price
describes the same share.

Give `pd.to_datetime` a format whenever dates are written with the day first: `03/11/2026` is the third of
November to the custodian and the eleventh of March to a parser left to guess. `pd.to_numeric(column,
errors="coerce")` turns anything unparseable into `NaN`, which is itself a missing-data decision: count
what it coerced.

## Assertions as data contracts

```python
assert not positions.duplicated(["account", "ticker"]).any(), "an account holds a ticker twice"
assert positions["quantity"].sum() == control_total, "quantities do not match the control total"
```

An `assert` states something that must be true of the data before anyone uses it. When it is false, Python
raises `AssertionError` with your message and the pipeline stops at the cause. Reduce every condition to a
single `True` or `False` with `.all()`, `.any()` or a comparison of two numbers; a bare Series after
`assert` raises "truth value is ambiguous". Python run with `-O` removes every `assert`, so checks on a
caller's arguments still use `raise ValueError` (A1.6). Asserts are for the facts your data must satisfy.

## The caveat

A table with no gaps is not a table with no problems: it may only mean the gaps were filled where nobody
can see. Report a figure with the treatment that produced it, which way that treatment errs, and the list
of what was filled.
