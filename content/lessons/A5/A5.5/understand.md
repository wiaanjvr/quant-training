# Window functions

Tobias wants a league table at every month end: each company's return since the previous month end, and
its place in its sector. `GROUP BY` cannot give it to him. Group by sector and month and you get one row per
sector and month, with the companies folded into a count or an average. Tobias wants every company kept,
with a number beside it that depends on the other companies in its sector. That is a **window function**.

## A window keeps the rows

```sql
SELECT date, ticker, close,
       AVG(close) OVER (PARTITION BY ticker) AS average_close
FROM prices;
```

`OVER (...)` turns an aggregate into a window function. `PARTITION BY ticker` splits the rows into one
group per company, as `GROUP BY` would, but nothing is collapsed: all 46,980 rows come back, each carrying
its own company's average.

| | `GROUP BY ticker` | `OVER (PARTITION BY ticker)` |
|---|---|---|
| Rows returned | one per group | every row |
| Columns you can show | the group keys and aggregates | every column, plus the window's result |

Inside `OVER`, `ORDER BY` puts each partition in order, which ranking, `LAG` and running totals need:
`function(...) OVER (PARTITION BY ... ORDER BY ... frame)`.

## When windows are computed

A query is evaluated in this order: `FROM` and joins, `WHERE`, `GROUP BY`, `HAVING`, **windows**, `SELECT`,
`ORDER BY`, `LIMIT`. Two consequences catch everybody once.

- **A window sees only the rows that survive `WHERE`.** Filter to October and the window never learns that
  September existed: 1 October has no previous close.
- **You cannot filter on a window's result in `WHERE`**, because it has not been computed yet. Compute it in
  a CTE (A5.4) and filter outside:

```sql
WITH daily AS (
    SELECT date, ticker,
           close / LAG(close) OVER (PARTITION BY ticker ORDER BY date) - 1 AS daily_return
    FROM prices
)
SELECT * FROM daily WHERE date >= '2026-10-01';
```

DuckDB, Snowflake and BigQuery offer `QUALIFY` for this; SQLite and PostgreSQL do not. Because windows run
after `GROUP BY`, a window can rank an aggregate: `RANK() OVER (ORDER BY COUNT(*) DESC)`.

## Ranking and ties

Each function below is computed `OVER (ORDER BY monthly_return DESC)`:

| `monthly_return` | `ROW_NUMBER()` | `RANK()` | `DENSE_RANK()` | `NTILE(2)` |
|---|---|---|---|---|
| 0.031 | 1 | 1 | 1 | 1 |
| 0.024 | 2 | 2 | 2 | 1 |
| 0.024 | 3 | 2 | 2 | 2 |
| 0.017 | 4 | 4 | 3 | 2 |

`ROW_NUMBER` numbers the rows and breaks ties arbitrarily: two runs may disagree unless the `ORDER BY` has
a tiebreaker (`monthly_return DESC, ticker`). `RANK` gives ties the same rank and then skips, like a sports
table. `DENSE_RANK` does not skip. `NTILE(n)` deals the ordered rows into `n` buckets as evenly as it can
(terciles, quartiles) and can split a tie across two buckets, so it needs a tiebreaker as well. In pandas
these are `rank(method="first")`, `rank(method="min")` and `rank(method="dense")`.

"Top three per sector" is a ranking computed in a CTE and filtered outside it: `WHERE place <= 3`.

## The row before: `LAG` and `LEAD`

```sql
close / LAG(close) OVER (PARTITION BY ticker ORDER BY date) - 1 AS daily_return
```

`LAG(close)` is the value on the previous row of the same partition, `LEAD(close)` the value on the next.
`LAG(close, 5)` looks five rows back. A company's first row has nothing before it, so its return is `NULL`,
just as `groupby("ticker")["close"].pct_change()` gives `NaN` (A3.5). A third argument would supply a
default instead, but for a return `NULL` is the honest answer. Leave out `PARTITION BY` and the whole table
is one partition: ALD's first close is divided by ABE's last.

"Previous" means the previous row, not the previous day. That makes month-end returns easy: reduce the
table to its month-end rows first, and `LAG` over those rows reaches back one month.

## Month ends come from the data

SQLite has no date type. Dates are text, and ISO text (`2024-03-29`) sorts and compares correctly.
`strftime('%Y-%m', date)` gives the month, and `date(date, 'start of month', '+1 month', '-1 day')` gives
the last calendar day of it. The last *trading* day is not calendar arithmetic: 31 March 2024 was a Sunday,
and real markets close for holidays. Take it from the prices themselves:

```sql
SELECT MAX(date) AS month_end FROM prices GROUP BY strftime('%Y-%m', date);
```

PostgreSQL has a real `date` type and would group by `date_trunc('month', date)`.

## Frames: which rows an aggregate sees

Ranking and `LAG` use only the order of the partition. `SUM`, `AVG`, `MAX` and the other aggregates use a
**frame**: the rows around the current one that they include.

```sql
CASE WHEN COUNT(*) OVER last_20 = 20 THEN AVG(close) OVER last_20 END AS avg_20d
...
WINDOW last_20 AS (PARTITION BY ticker ORDER BY date ROWS BETWEEN 19 PRECEDING AND CURRENT ROW)
```

`ROWS` counts rows: nineteen before and the current one make twenty. On a company's fifth day the frame
holds five rows and `AVG` averages five, where pandas' `rolling(20).mean()` returns `NaN` until twenty values
exist. Counting the frame, as above, reproduces pandas. The `WINDOW` clause, after `WHERE` and before
`ORDER BY`, names a window once so that several functions can share it.

`RANGE` frames go by the *value* of the `ORDER BY` column and always include the current row's **peers**,
the rows with an equal value. That is where the surprise lives. With an `ORDER BY` and no frame written,
the frame is `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`:

| Frame | Rows in it |
|---|---|
| none, no `ORDER BY` | the whole partition |
| none, with `ORDER BY` | the start of the partition to this row, **plus its peers** |
| `ROWS BETWEEN 19 PRECEDING AND CURRENT ROW` | the twenty rows ending here (fewer at the start) |
| `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` | the start to this row, no peers |

So a running cash balance ordered by date shows every transaction of a busy day with the end-of-day figure,
and `LAST_VALUE(close) OVER (ORDER BY date)` returns the current row's own close, because the default frame
stops there. Write the frame whenever you mean one, and give the `ORDER BY` a tiebreaker.

## Running totals and the running peak

```sql
SUM(amount) OVER (PARTITION BY account_id ORDER BY transaction_id
                  ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cash_balance

MAX(close)  OVER (PARTITION BY ticker ORDER BY date
                  ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_peak
```

The running peak is A1.4's high-water mark and pandas' `cummax()`. Drawdown is `close / running_peak - 1`:
zero at a new high, negative below it. The deepest fall is the most negative value of that column, which
takes one more step in a CTE.

## The caveat

A window query that runs is not a window query that is right. A missing `PARTITION BY`, a default frame or
a `WHERE` in the wrong place each produce numbers that look entirely plausible. Check a few against an
independent calculation, in pandas or by hand, before anyone relies on them. And a league table describes a
month that has ended: March's sector leader tells you nothing about April.
