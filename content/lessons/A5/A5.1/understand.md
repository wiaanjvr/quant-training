# Relational databases and SQL fundamentals

Dev's fourteen spreadsheets disagree because each keeps its own copy of the same facts: an adviser typed into
six sheets and changed in one is now wrong in five. The cure is a design rule: **store each fact once, and
let every question read it from that one place.** That is what a relational database does. The firm's is
`firm.db`, a SQLite file, and you question it in SQL.

## Tables, rows and keys

A **relation** is a table: named columns, each holding one kind of value, and rows, each stating one fact,
such as "account ACC0053 holds 89,300 ELB, bought at an average 54.977, worth 4,977,582.00".

| Table | One row is | Primary key |
|---|---|---|
| `clients` | a family, trust or foundation | `client_id` |
| `accounts` | one account at the custodian | `account_id` |
| `securities` | one listed company | `ticker` |
| `holdings` | one position: one account's holding of one security | `(account_id, ticker)` |
| `transactions` | one movement of cash or shares | `transaction_id` |
| `prices`, `fx_rates`, `fundamentals` | one close, rate or fiscal year | `(date, ticker)`, `(date, currency)`, `(ticker, fiscal_year)` |

The **primary key** is the column, or combination of columns, that identifies exactly one row; the database
refuses a second row with the same key. A **foreign key** holds another table's key: `accounts.client_id`
points at a row of `clients`, so the adviser's name is stored once and every account reaches it there.

Two habits follow. **Ask by key, not by name**: `name LIKE 'Lindqvist%'` matches the Lindqvist Foundation
(C003) and the Lindqvist Estate (C031), two families. And **a table has no order**: it is a set of rows.

## Asking a question: SELECT

```sql
SELECT ticker, quantity, market_value
FROM holdings
WHERE account_id = 'ACC0053' AND market_value > 2000000
ORDER BY market_value DESC
LIMIT 3;
```

`WHERE` keeps the rows whose condition is true, `SELECT` chooses and computes columns, `ORDER BY` sorts
(ascending unless `DESC`) and `LIMIT` keeps the first rows. Text goes in single quotes. Conditions use `=`,
`<>`, `<`, `>=`, `AND`, `OR`, `NOT`, `ticker IN ('ELB', 'FEL')`, `date BETWEEN '2026-04-01' AND
'2026-06-30'` (both ends included) and `name LIKE 'Lind%'` (`%` matches any text).

You did all of this in pandas in A3.4:

| SQL | pandas |
|---|---|
| `WHERE a > 1 AND b = 'X'` | `df.loc[(df["a"] > 1) & (df["b"] == "X")]` |
| `ORDER BY a DESC, b` | `df.sort_values(["a", "b"], ascending=[False, True])` |
| `LIMIT 3` | `.head(3)` |
| `SELECT DISTINCT adviser` | `df["adviser"].drop_duplicates()` |

A column can be an expression, named with `AS`:

```sql
SELECT ticker,
       market_value / 1000000.0  AS value_millions,
       market_value / quantity   AS close_on_the_day
FROM holdings
WHERE account_id = 'ACC0053';
```

`DISTINCT` removes repeated result rows: `SELECT DISTINCT adviser FROM clients` lists each adviser once.
Sort to a **total order**: if rows can tie on the first key, add a second (the primary key always works).

### Where SQLite differs

At work you will also meet PostgreSQL. In SQLite, dates are ISO text (`'2026-10-30'`), which compares
correctly as text; `date()` and `strftime()` do date arithmetic. `||` joins text.
A comparison gives 1 or 0: there is no boolean type. `7 / 2` is `3` when both are integers (as in
PostgreSQL), so write `7 / 2.0`. The standard spells `LIMIT 3` as `FETCH FIRST 3 ROWS ONLY`. And type
affinity lets a column declared `INTEGER` store text, which is why `firm.db` guards its codes with `CHECK`.

## The order in which a query is evaluated

A query is written SELECT, FROM, WHERE, ORDER BY, LIMIT, but evaluated in this order:

1. `FROM`: which table
2. `WHERE`: which rows
3. `SELECT`: compute the columns and give them their aliases
4. `DISTINCT`: drop repeated result rows
5. `ORDER BY`: sort
6. `LIMIT`: keep the first rows

So `WHERE value_millions > 3` cannot see the alias created by SELECT, and standard SQL and PostgreSQL
reject it. `ORDER BY value_millions` works, because ORDER BY runs after SELECT. SQLite accepts an alias in
WHERE as an extension, with a trap: if the alias has the same name as a real column, WHERE uses the column.
Repeat the expression in WHERE instead. And LIMIT runs last, so "the three largest" needs ORDER BY first.

## NULL: a value that is not there

A deposit moves no shares, so its `ticker`, `quantity` and `price` are **NULL**: absent or unknown, not
zero and not empty text. Comparisons with it are *unknown*, so SQL has three truth values:

| Expression | Result |
|---|---|
| `NULL = NULL`, `NULL <> 'ALD'`, `NULL > 3` | NULL |
| `NOT NULL` | NULL |
| `NULL AND FALSE` / `NULL AND TRUE` | FALSE / NULL |
| `NULL OR TRUE` / `NULL OR FALSE` | TRUE / NULL |
| `quantity * price`, `'BUY ' \|\| ticker` when one side is NULL | NULL |

**WHERE keeps a row only when its condition is TRUE**, so NULL behaves like FALSE there, silently. Three
consequences:

- `WHERE ticker = NULL` finds nothing. Ask `WHERE ticker IS NULL`, or `IS NOT NULL`.
- `WHERE ticker <> 'ALD'` drops every cash movement along with the Aldermoor lines. If you mean "everything
  except Aldermoor", say so: `WHERE ticker IS NULL OR ticker <> 'ALD'`.
- NULL spreads through arithmetic and `||`. `COALESCE(a, b, ...)` returns its first argument that is not
  NULL, as in `COALESCE(quantity, 0)`: use it only when you know what the gap means, as with `fillna` in A3.6.

### Lists, and the NOT IN trap

`IN` also accepts a query that returns one column, which lets one table's keys pick rows from another:

```sql
SELECT ticker, market_value
FROM holdings
WHERE account_id IN (SELECT account_id FROM accounts WHERE client_id = 'C012');
```

`x NOT IN (a, b, c)` means `x <> a AND x <> b AND x <> c`. If any item is NULL, that comparison is NULL for
every row, the whole condition can never be TRUE, and the query returns **nothing**. A typed list shows you
the NULL; a list produced by a query hides it. If the inner column can hold NULL, exclude it there:
`... WHERE ticker IS NOT NULL`. A5.2 shows forms that never fall into the trap.

Sorting has its own NULL rule: SQLite puts NULLs first in an ascending sort and PostgreSQL puts them last.
`ORDER BY lifted NULLS LAST` makes the choice explicit in both.

## The caveat

A query that runs is not a query that is right. A NULL in a condition removes rows without a warning, so
know roughly how many rows a result should have, and check. One fact in one place ends the disagreement
between copies; it does not make the one copy correct.
