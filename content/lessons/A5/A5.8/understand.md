# Indexing and query optimisation

The month-end exposure query now takes eleven minutes on the production database, and while it runs the
advisers cannot save a change to a client's holdings. Your copy of `firm.db` is a sample, three years of 60
companies, so the same query takes under a second here. That is the first lesson: a timing on a sample
tells you little about production. The **query plan**, SQLite's description of how it will find the rows,
is the same at either size, and it is the evidence this lesson teaches you to read.

## Scan or search

A table is stored in the order its rows arrived. To find one security's prices, SQLite must read all
46,980 rows and keep the few that match: a **scan**. An **index** is a second structure, a B-tree holding
chosen columns in sorted order, each entry pointing back to its row. Finding a value in a sorted tree takes
a handful of steps however large the table is: a **search**. Doubling a table doubles a scan; it adds about
one step to a search.

```sql
CREATE INDEX idx_prices_ticker_date ON prices (ticker, date);
DROP INDEX idx_prices_ticker_date;
```

`firm.db` has no indexes of its own beyond the ones SQLite builds for every primary key, named
`sqlite_autoindex_<table>_1`. The key of `prices` is `(date, ticker)`, so its index is sorted by date first.

## Reading EXPLAIN QUERY PLAN

```sql
EXPLAIN QUERY PLAN
SELECT date, close FROM prices
WHERE ticker = 'KGN' AND date >= '2026-09-01' AND date < '2026-10-01';
```

| `detail` says | Meaning |
|---|---|
| `SCAN prices` | every row is read |
| `SEARCH prices USING INDEX sqlite_autoindex_prices_1 (date>? AND date<?)` | the index narrows the rows by date only: every security's September, 1,320 entries, to keep 22 |
| `SEARCH prices USING INDEX idx_prices_ticker_date (ticker=? AND date>? AND date<?)` | straight to KGN's September: 22 entries |
| `... USING COVERING INDEX ...` | the index holds every column the query needs, so the table is never read |
| `USE TEMP B-TREE FOR ORDER BY` | the rows arrive unsorted and are sorted afterwards |
| `CORRELATED SCALAR SUBQUERY` | the subquery runs again for every outer row: what it does inside is multiplied |
| `AUTOMATIC COVERING INDEX` | SQLite builds a temporary index for this one query, every time it runs |

The word SEARCH is not the end of the reading. **The parentheses say which columns the index narrowed by.**
Everything else is filtered row by row.

## Composite indexes: column order

An index on `(ticker, date)` is sorted like a phone book by surname, then first name. It serves
`ticker = ?`, and `ticker = ? AND date` in a range, but not `date` alone: the dates are scattered across
every ticker. The primary key `(date, ticker)` is the reverse. Put the columns you test for equality first
and the one you search by range last. A query that names only the second column of an index cannot use it
to search.

An index that also contains the columns the query returns, such as `(ticker, date, close)` for a price
chart, is **covering**: the answer is read from the index alone.

## Sargability

A predicate can use an index only when the indexed column stands **alone** on one side of the comparison
(a *search argument*, hence "sargable"). Wrap the column in a function or arithmetic and SQLite must
compute the expression for every row before it can compare:

| Not sargable | Sargable rewrite |
|---|---|
| `date(date) = '2026-09-30'` | `date = '2026-09-30'` |
| `strftime('%Y-%m', date) = '2026-09'` | `date >= '2026-09-01' AND date < '2026-10-01'` |
| `substr(ticker, 1, 2) = 'KG'` | `ticker >= 'KG' AND ticker < 'KH'` |
| `upper(ticker) = 'KGN'` | `ticker = 'KGN'`, if tickers are stored in capitals |
| `amount * -1 > 1000000` | `amount < -1000000` |

A function on the **value** side is harmless: `ticker = upper('kgn')` searches. SQLite's `LIKE` ignores
case, so `ticker LIKE 'KG%'` cannot use an ordinary index; `GLOB 'KG*'`, which respects case, can. Where an
expression truly cannot be avoided, SQLite can index the expression itself:
`CREATE INDEX ... ON prices (substr(ticker, 1, 2))`.

A rewrite must return the **same rows**. Dates are stored as text, so a date with a time,
`'2026-09-30 17:05:00'`, sorts after `'2026-09-30'`: `BETWEEN '2026-09-01' AND '2026-09-30'` silently drops
it. A half-open range, `>=` the first day and `<` the first day of the next month, keeps it. Before you
remove `upper()`, check that no ticker is stored in lower case.

## What indexes cost

- **Writes.** Every index is another B-tree updated on every `INSERT`, `UPDATE` and `DELETE`. The morning
  price load writes the table, its key index, and each index you add.
- **Storage.** `SELECT name, SUM(pgsize) FROM dbstat GROUP BY name` shows that `(ticker, date)` on prices
  takes about 1 MB beside the table's 1.6 MB.
- **Indexes nobody uses.** An index on `(ticker)` is redundant beside `(ticker, date)`, and an index on
  `(date)` beside the primary key: every query either could serve, the other serves too. SQLite keeps no
  usage statistics (PostgreSQL's `pg_stat_user_indexes` does), so check the plans of the queries you run.

An index helps when a query needs a small part of a table. The exposure query needs nearly every trade
before the month end; for that, `SCAN transactions` is the cheapest way, and an index would only add cost
to every trade booked.

## Measuring fairly

Plans first, then timing. When you do time a query, time the same work: check that the old and new queries
return the same rows, run each several times, and compare medians, as in lesson A3.12. In SQLite's default
journal mode a long read also holds a lock that makes writers wait; that is why the advisers are stuck.
A faster query shortens the wait, and WAL mode (`PRAGMA journal_mode = WAL`) lets writers proceed while
others read.

## The caveat

A fast query is not a right query. An index never changes a result, but a rewrite can, and the only
evidence that it did not is a comparison of rows with the query it replaces.
