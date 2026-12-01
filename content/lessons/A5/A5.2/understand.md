# Joins

Storing each fact once means every useful question needs more than one table. `holdings` knows the ticker,
quantity and value; the company's name is in `securities`; the family and the currency are in `accounts`;
the rate is in `fx_rates`. A **join** puts them side by side. The same operation that combines tables can
also drop rows and multiply them without a word, which is how one family's Blackwater position came out
twice its size. You met all of this in pandas in A3.4; SQL behaves the same way, minus the safety catch.

## INNER JOIN

```sql
SELECT h.account_id, h.ticker, s.name, h.market_value
FROM holdings AS h
JOIN securities AS s ON s.ticker = h.ticker
WHERE h.account_id = 'ACC0053';
```

A join considers every pair of rows, one from each table, and returns the pairs for which the `ON`
condition is true. `JOIN` means `INNER JOIN`: a row with no partner disappears. `AS h` gives the table an
**alias**, and `h.ticker` says which table a column comes from. Aliases are required as soon as two tables
share a column name (`currency` is in `accounts` and in `securities`) and when one table appears twice.

The ON condition must name the **whole key** of the table you look up. A rate is identified by date and
currency, so a rate lookup needs both:

```sql
JOIN fx_rates AS f ON f.currency = a.currency AND f.date = '2026-10-30'
```

Chains are normal: `holdings` joins `accounts` on `account_id`, which joins `clients` on `client_id`. Each
step follows a foreign key to the primary key it points at, as you did by hand in A5.1.

## Outer joins

`fx_rates` has no USD row, because a dollar is worth one dollar. An inner join from dollar positions to
`fx_rates` therefore drops them. A **LEFT JOIN** keeps every row of the left-hand table and fills the
right-hand columns with NULL where nothing matched:

```sql
SELECT h.ticker, h.market_value * COALESCE(f.usd_per_unit, 1.0) AS market_value_usd
FROM holdings AS h
JOIN accounts AS a ON a.account_id = h.account_id
LEFT JOIN fx_rates AS f ON f.currency = a.currency AND f.date = '2026-10-30';
```

The NULL is a question you must answer, here with the one rate that is true by definition. `RIGHT JOIN`
keeps every row of the right-hand table instead, and `FULL OUTER JOIN` keeps every row of both. SQLite has
supported both only since version 3.39 (2022); PostgreSQL always has.

**Where a condition goes matters for an outer join.** In ON, a condition decides which rows match. In WHERE,
it runs after the join and decides which rows survive. `LEFT JOIN fx_rates f ON f.currency = a.currency
WHERE f.date = '2026-10-30'` drops every dollar row again, because `NULL = '2026-10-30'` is not true:
conditions on the right-hand table of a LEFT JOIN belong in its ON clause.

| SQL | pandas |
|---|---|
| `JOIN ... ON` | `merge(how="inner", on=...)` |
| `LEFT JOIN`, `FULL OUTER JOIN` | `how="left"`, `how="outer"` |
| `WHERE b.key IS NULL` after a LEFT JOIN | `indicator=True`, `_merge == "left_only"` |
| nothing | `validate="many_to_one"` |

## Cardinality: how many rows should come back

A join returns **one row for every matching pair**:

| Keys | Relationship | Rows returned |
|---|---|---|
| unique on both sides | one-to-one | at most the smaller table's rows |
| repeated on the left, unique on the right | many-to-one | the left table's rows, never more |
| unique on the left, repeated on the right | one-to-many | one per right-hand row: an account becomes its positions |
| repeated on both sides | many-to-many | the product, per key |

One-to-many is often exactly what you want: `accounts JOIN holdings` turns three Okafor accounts into 25
positions. The danger is a join you believe is many-to-one that is not. Join on half of `fx_rates`'s key
and each sterling position meets 783 rates. Join `holdings` to a table that lists a share once per exchange
and every holding of a dual-listed share appears once per exchange, at a slightly different price.

The last row of the pandas table is the important one: SQL has no `validate=`. Nothing stops a join that
multiplies. The guard is a habit:

1. Before the join, say which side should be unique and on which columns. Join on its whole key.
2. After it, compare the row count with the table you started from. A valuation of 28 positions has 28 rows.
3. Reconcile: the joined values must agree with the unjoined source. A break query that returns the rows
   that disagree, and should return none, is an assertion written in SQL. Compare money to the cent, as in
   A1.1: with `<>` this query reports 127 "breaks" that are only float noise.

```sql
SELECT h.account_id, h.ticker, h.market_value, h.quantity * p.close AS joined_value
FROM holdings AS h
JOIN prices AS p ON p.ticker = h.ticker AND p.date = '2026-10-30'
WHERE ABS(h.quantity * p.close - h.market_value) >= 0.005;
```

## Anti-joins: the rows with no partner

Reconciliation is mostly about what is *missing*: positions the custodian does not report, accounts with no
trade. An **anti-join** keeps the rows of one table that have no match in another. Two forms are safe:

```sql
-- USD securities that ACC0041 does not hold
SELECT s.ticker
FROM securities AS s
LEFT JOIN holdings AS h ON h.ticker = s.ticker AND h.account_id = 'ACC0041'
WHERE s.currency = 'USD' AND h.account_id IS NULL;

-- USD securities that ACC0041 has never traded
SELECT s.ticker
FROM securities AS s
WHERE s.currency = 'USD'
  AND NOT EXISTS (SELECT 1 FROM transactions AS t
                  WHERE t.account_id = 'ACC0041' AND t.ticker = s.ticker);
```

In the LEFT JOIN form, the account condition is in ON, and WHERE tests a column that is never NULL in a real
match, such as the right-hand table's key. `NOT EXISTS` runs its inner query once for each outer row (it is
*correlated* through `s.ticker`) and asks only whether a matching row exists.

The third form, `NOT IN (SELECT ...)`, is the one from A5.1's warning. The account's deposits and fees have
a NULL ticker, so the list contains NULL, every comparison is unknown and the query returns nothing. Use
NOT IN only on a column that cannot be NULL, and prefer the two forms above.

## The caveat

A join that runs is not a join that is right. The query that doubled Blackwater was syntactically
perfect and fast. Count the rows, name the key, and reconcile with the table you started from, every time.
