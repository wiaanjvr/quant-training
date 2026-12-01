# Data transformations: reshaping and time

The vendor sends prices the way a database stores them: one row per company per business day, 46,980 rows
of `date`, `ticker`, `close`. Tobias's monthly pack needs the opposite: one column per company, one row per
month-end, and the return over each month. Getting there takes two kinds of operation. **Reshaping** moves
the same numbers between a long layout and a wide one. **Resampling** changes their frequency, from daily
to monthly. Do either carelessly and nothing fails: you simply get a different number.

## Long and wide

| Layout | One row per | Good for |
|---|---|---|
| long | observation: (date, ticker, close) | storing, appending, filtering, `groupby` |
| wide | date, with one column per company | arithmetic through time: each column is a price series |

```python
wide = prices.pivot(index="date", columns="ticker", values="close")
```

Every distinct date becomes a row, every distinct ticker a column, and each close lands where its date and
ticker meet. A pair that is absent from the long file becomes `NaN` in the wide one: the wide shape shows
gaps that the long one hides.

`pivot` refuses to guess. If the vendor resends a row, so that one company has two closes on one date,
`pivot` raises a `ValueError`. `pivot_table` accepts the same arguments and **averages** the duplicates
without a word, reporting a price that never traded. Use `pivot_table` when you mean to summarise (the
average close by sector and year); use `pivot` when you mean to reshape.

The way back to long is `melt`, after moving the dates out of the index into a column:

```python
long = wide.reset_index().melt(id_vars="date", var_name="ticker", value_name="close")
```

`stack` and `unstack` do the same job through the index: `wide.stack()` is a Series indexed by
(date, ticker), and `unstack()` turns it back into columns. `stack` drops missing values; `melt` keeps them.

## Dates as the index

Pivot only after `pd.to_datetime` has turned the text dates into real dates (A3.3). The index is then a
`DatetimeIndex`: `wide.loc["2024-03"]` selects a month, and the table can be resampled. Text dates sort and
group as text, and `resample` refuses them outright.

## Resampling to month-ends

```python
month_end = wide.resample("ME").last()
```

`resample` is a `groupby` on time. `"ME"` puts every row into its calendar month and labels the group with
the month's last calendar day; `.last()` keeps the last value in each group. March 2024 ended on a Sunday,
so its row is labelled 31 March and holds the closes of Friday 29 March. Other rules work the same way:
`"W-FRI"` for weeks ending on Friday, `"QE"` for quarter-ends, `"YE"` for year-ends.

## Month-end returns come from month-end prices

$$R_m = \frac{P_m}{P_{m-1}} - 1$$

where $P_m$ is the last close of month $m$ and $P_{m-1}$ the last close of the month before. Two shortcuts
look reasonable and are wrong. **Averaging** the month's daily returns gives a daily rate, about a
twenty-first of the monthly figure. **Adding** them ignores compounding: a share that rises 10% and then
falls 10% has a sum of zero and a return of $1.1 \times 0.9 - 1 = -0.01$. Compounding the daily returns,
$1 + R_m = \prod_{d \in m} (1 + r_d)$, does give the right answer when no day is missing, because the
product telescopes back to the two month-end prices.

## `pct_change` and its `fill_method` trap

```python
monthly = month_end.pct_change(fill_method=None).iloc[1:]
```

`pct_change` divides each row by the row before and subtracts one, column by column. The first row has
nothing before it, so it is `NaN` and is dropped. By default, pandas 2 first **forward-fills** missing
prices (the default is deprecated, and you will see a `FutureWarning`). A share with no price for a month
then shows a return of exactly `0.0`, and the following month's return quietly spans two months. Neither
number happened. `fill_method=None` leaves a missing price as a missing return.

## Rolling windows

```python
daily = wide.pct_change(fill_method=None).iloc[1:]
vol_63 = daily.rolling(63).std() * np.sqrt(252)
```

`rolling(63)` looks back over the trailing 63 rows at every date. Until 63 returns exist the result is
`NaN`; that is the default `min_periods`, and it is right, because a 63-day volatility made of five days is
a different statistic under the same name. `std` here is the sample standard deviation (`ddof=1`);
`np.std` on an array uses `ddof=0`.

Volatility is quoted per year. If daily returns are roughly independent, their variances add up over $T$
days, so the standard deviation grows with $\sqrt{T}$:

$$\sigma_{\text{annual}} = \sigma_{\text{daily}} \times \sqrt{252}$$

where 252 is the market's count of trading days in a year. This data set has about 261 business days a
year because it has no public holidays; the firm still uses 252, so that its figures compare with everyone
else's. `expanding()` is the companion of `rolling`: a window that starts at the first row and only grows.

## Growth and drawdown for every company at once

The formulas from A1.1 and A1.4 apply to a whole table, one column at a time:

```python
growth = 100 * (1 + daily).cumprod()        # value of 100 invested, compounding
drawdown = growth / growth.cummax() - 1     # fall from the running peak, zero or negative
```

`cumprod` multiplies down each column, `cummax` keeps each column's running maximum, and the division
aligns them cell by cell. Sixty companies, one line each.

## The caveat

Every number in this lesson depends on a choice you should state beside it. A month-end return depends on
one closing price, so a single bad close on the last day of a month distorts two monthly returns. A rolling
volatility depends on its window: 21 days reacts to last week, 252 days remembers last year, and neither is
the volatility. Both describe a window of the past. Neither is a forecast.
