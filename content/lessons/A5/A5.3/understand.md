# Aggregations

Dev's three spreadsheets were built from the same holdings book, valued at the same close on 30 October
2026, and they give three totals for the firm:

| Spreadsheet | Total |
|---|---|
| By currency | 1,222,728,145.15 |
| By adviser | 1,472,792,567.26 |
| By account type | 491,670,604.90 |

Two of them are wrong, for two different reasons, and neither reason raised an error. This lesson is about
turning many rows into a few honest numbers, and about the two mistakes that make aggregates lie.

## GROUP BY: one output row per group

```sql
SELECT a.currency,
       COUNT(*)            AS positions,
       SUM(h.market_value) AS market_value
FROM holdings AS h
JOIN accounts AS a ON a.account_id = h.account_id
GROUP BY a.currency
ORDER BY a.currency;
```

`GROUP BY` sorts the joined rows into piles, one per distinct value of the grouping columns, and the
aggregates collapse each pile into one row. So before you write a grouped query, say what one output row
**is**: here, one currency. With `GROUP BY c.adviser, a.account_type`, one row is one adviser's book of one
account type, and an adviser with no trust accounts simply has no trust row.

Every column in the `SELECT` list must either be a grouping column or sit inside an aggregate. PostgreSQL
refuses anything else. **SQLite does not**: it accepts a "bare" column and fills it from some row of the
group, without saying which. Write portable queries and group by every column you show.

The clauses run in this order: `FROM` and the joins, `WHERE`, `GROUP BY`, `HAVING`, `SELECT`, `ORDER BY`.
That order explains most of what follows. It is `groupby(...).agg(...)` from A3.4, with one difference
worth remembering: pandas leaves out rows whose key is missing unless you pass `dropna=False`, while SQL
keeps them, in a single group whose key is NULL.

## Aggregate functions and NULL

| Aggregate | Gives | NULL inputs |
|---|---|---|
| `COUNT(*)` | the number of rows | counted |
| `COUNT(col)` | rows where `col` is not NULL | skipped |
| `COUNT(DISTINCT col)` | different non-NULL values | skipped |
| `SUM(col)` | the total | skipped; NULL if nothing is left |
| `AVG(col)` | `SUM(col) / COUNT(col)` | skipped, so they shrink the divisor |
| `MIN(col)`, `MAX(col)` | smallest, largest | skipped |

After a join, a row is no longer a holding, an account or a family: it is whatever the join produced. On
`clients JOIN accounts JOIN holdings`, `COUNT(*)` counts positions. A family with three accounts and
twenty-eight positions is one family, three accounts and twenty-eight rows, so count families with
`COUNT(DISTINCT c.client_id)`.

Two smaller traps. A ratio of two integers is integer division in SQLite and PostgreSQL alike, so
`COUNT(DISTINCT a.account_id) / COUNT(DISTINCT c.client_id)` gives 2 where you meant 2.2: multiply by `1.0`
first. And `SUM` of no values is NULL, not zero; SQLite's own `TOTAL()` returns `0.0`, but it exists only in
SQLite.

## The first wrong total: adding rand to dollars

The currency spreadsheet ended with `SUM(h.market_value)` over every holding. Of that 1.22 billion,
795.8 million is South African rand, worth about 45.4 million US dollars. A sum is only meaningful when its
inputs share a unit, so convert **each row** before adding:

```sql
SELECT ROUND(SUM(h.market_value *
             CASE WHEN a.currency = 'USD' THEN 1.0 ELSE fx.usd_per_unit END), 2) AS aum_usd
FROM holdings AS h
JOIN accounts AS a ON a.account_id = h.account_id
LEFT JOIN fx_rates AS fx
       ON fx.currency = a.currency
      AND fx.date = '2026-10-30';
```

`fx_rates` has no USD row, because a dollar is always one dollar. An inner join would drop all 324
US-dollar holdings, and so would putting `fx.date = '2026-10-30'` in `WHERE` instead of `ON`: the
condition is false for the NULL rate on every unmatched row, which turns the LEFT JOIN back into an inner
join and gives 214 million. The date belongs in `ON`, where it decides which rate matches, and it must be
there at all: without it each holding meets that currency's rate on all 783 days. Notice the `CASE` rather
than `COALESCE(fx.usd_per_unit, 1.0)`. The two agree today, but if the ZAR rate for the day were missing,
`COALESCE` would value rand at par without a murmur. `CASE` leaves those values NULL, and
`COUNT(*) - COUNT(value)` tells you how many holdings could not be converted.

## The second wrong total: double counting through a join

Thomas built the adviser tab so that Eleanor would see revenue beside assets, and joined each account's 2026
fee transactions to its holdings. Most accounts paid three quarterly fees in 2026, so every holding met three
fee rows and was summed three times: 1.47 billion. The fees were wrong too, each one counted once per
holding.

A `SUM` is right only if each row of the table you are measuring appears exactly once after the joins.
Joining two different "many" tables to the same account multiplies them by each other, and nothing raises.
Count the rows before and after each join, as in A5.2. For now, measure holdings and fees in separate
queries; A5.4 shows how to combine them safely in one.

## WHERE filters rows, HAVING filters groups

`WHERE` runs before grouping and sees single rows. `HAVING` runs after and sees groups, so it can test an
aggregate:

```sql
SELECT c.adviser, SUM(h.market_value) AS discretionary_value
FROM ...
WHERE a.account_type = 'discretionary'
GROUP BY c.adviser
HAVING SUM(h.market_value) > 50000000;
```

An aggregate in `WHERE` is an error ("misuse of aggregate"). A row condition in `HAVING` is legal in
SQLite only through the bare-column rule, which tests one arbitrary row of the group. And `HAVING` meets
NULL as `WHERE` does: if a family has no holdings, its `SUM` is NULL, `NULL < 20000000` is NULL, and the
family vanishes from a list of small books. Use `COALESCE(SUM(...), 0)` when nothing means zero.

## Conditional aggregation

One pass over the rows can fill many columns, each summing only the rows it cares about:

```sql
SUM(CASE WHEN a.currency = 'ZAR' THEN usd_value ELSE 0 END)   AS in_zar,
SUM(usd_value) FILTER (WHERE a.account_type = 'trust')         AS trust,
COUNT(*)       FILTER (WHERE a.account_type = 'trust')         AS trust_positions
```

This is a pivot: rows become columns. Without `ELSE 0`, a group with no rand gives NULL, and so does
`SUM(...) FILTER (...)`; `COUNT` never returns NULL. Because SQLite stores booleans as 0 and 1,
`SUM(a.currency = 'ZAR')` counts rand positions there; PostgreSQL wants `FILTER` or a `CASE`. SQLite has no
`PIVOT` keyword and no `ROLLUP` or `GROUPING SETS`, which PostgreSQL uses for subtotals; here every
breakdown is its own `GROUP BY`.

## The caveat

When every breakdown adds up to 491,670,604.90, you have proved that they were all built from one base and
that no join lost or repeated a row. You have not proved the base is right. A stale price or a wrong rate
passes through every breakdown equally and reconciles perfectly. A clean total is not a correct total.
