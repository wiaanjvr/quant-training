# Subqueries and CTEs

Camille's question sounds like one number: what is the Okafor family worth with us? The client list cannot
answer it. The family's money sits in two trusts; the trusts own companies; one company is owned by both
trusts; some companies own others; and each company holds its own account. And A5.3 left a debt: assets
under management without cash, because holdings and transactions joined in one query multiplied each other.
Both problems are solved by the same idea: **a query can use the result of another query**.

## Subqueries: a query inside a query

A **scalar subquery** returns one value and can stand wherever a value can:

```sql
SELECT account_id,
       market_value / (SELECT SUM(market_value) FROM holdings WHERE account_id = 'ACC0053') AS weight
FROM holdings
WHERE account_id = 'ACC0053';
```

If it finds no row it gives NULL. If it finds several, **SQLite quietly uses the first**; PostgreSQL stops
with an error. Make sure a scalar subquery can only ever return one row.

A **row subquery** returns one row of several values, compared as a unit:
`WHERE (currency, date) = (SELECT currency, MAX(date) FROM fx_rates WHERE currency = 'GBP')`. SQLite has
supported row values since 3.15. A **table subquery** returns rows: after `IN`, as in A5.1, or in `FROM`,
where it acts as a table for the rest of the query.

## Correlated subqueries, and what they cost

A subquery that refers to the outer query's row is **correlated**: it is evaluated again for each outer row.

```sql
SELECT a.account_id,
       (SELECT MAX(t.date) FROM transactions AS t WHERE t.account_id = a.account_id) AS last_movement
FROM accounts AS a;
```

That is 72 evaluations. `transactions` has no index on `account_id`, so each one reads all 6,166 rows:
about 444,000 row reads for a 72-row answer. Instant here, painful at a hundred times the size.
`EXPLAIN QUERY PLAN` shows the work as `CORRELATED SCALAR SUBQUERY`; A5.8 shows how an index removes it.
Often a `GROUP BY` joined once does the same job in one pass.

## EXISTS and NOT EXISTS

`EXISTS (subquery)` is true if the subquery returns at least one row, and it stops at the first. It asks
exactly the question "is there any?":

```sql
SELECT a.account_id
FROM accounts AS a
WHERE NOT EXISTS (SELECT 1 FROM transactions AS t
                  WHERE t.account_id = a.account_id
                    AND t.type IN ('BUY', 'SELL')
                    AND t.date >= '2026-07-01');
```

`NOT EXISTS` is the anti-join of A5.2, and unlike `NOT IN` it cannot be emptied by a NULL. Twelve
securities have had no transaction since 1 September, yet `WHERE ticker NOT IN (SELECT ticker FROM
transactions WHERE date >= '2026-09-01')` returns none of them, because the deposits and fees in that list
have a NULL ticker. In SQLite, `EXISTS` is 1 or 0, so it can also be a column.

## WITH: naming the steps

A **common table expression** names a query so that later steps can use it like a table:

```sql
WITH held AS (
    SELECT account_id, SUM(market_value) AS holdings_local FROM holdings GROUP BY account_id
),
cash AS (
    SELECT account_id, SUM(amount) AS cash_local FROM transactions GROUP BY account_id
)
SELECT a.account_id, COALESCE(held.holdings_local, 0) + COALESCE(cash.cash_local, 0) AS value_local
FROM accounts AS a
LEFT JOIN held ON held.account_id = a.account_id
LEFT JOIN cash ON cash.account_id = a.account_id;
```

This is the cure for A5.3's fan-out: each "many" table is reduced to one row per account **before** the
two meet, so every join that follows is one-to-one. A CTE is to a query what a function from A1.5 is to a
script: one named step with one job, written once and used by name, which makes a long query readable
from top to bottom. Unlike a function it takes no arguments and exists only for its one statement. SQLite
may compute a CTE once or fold it into the query that uses it; `AS MATERIALIZED` asks for the first.

## Recursive CTEs: walking a hierarchy

A recursive CTE has two parts joined by `UNION ALL`: an **anchor**, which gives the first rows, and a
**step**, which refers to the CTE itself and produces the next rows from the previous ones. SQLite repeats
the step until it produces nothing new.

```sql
WITH RECURSIVE walk(entity_id, share, depth) AS (
    SELECT owned_id, percent / 100.0, 1
    FROM ownership WHERE owner_id = 'OKF'                       -- anchor: one level down
    UNION ALL
    SELECT o.owned_id, w.share * o.percent / 100.0, w.depth + 1  -- step: one more level
    FROM walk AS w
    JOIN ownership AS o ON o.owner_id = w.entity_id
)
SELECT entity_id, SUM(share) AS effective_share
FROM walk
GROUP BY entity_id;
```

Each row of `walk` is one **route** from the household to an entity, carrying the product of the shares
along it: owning 75% of a company that owns 60% of another is owning 0.75 × 0.6 = 0.45 of it. When an
entity has two owners inside the family, it is reached by two routes and appears twice; the final
`GROUP BY` adds the routes up. Aggregate after the recursion: SQLite does not allow an aggregate in the
step. And keep `UNION ALL`. Plain `UNION` drops rows that are exact duplicates, and two routes that arrive
with the same share at the same depth are exact duplicates, so half a company would silently vanish.

SQLite accepts `WITH` without the word `RECURSIVE`; PostgreSQL requires it, so write it.

## Guarding against loops

The register is typed by hand. If a company is entered as owning part of its own parent, the step can go
round that loop forever. Two guards, for two different jobs:

- **A depth limit**, `WHERE w.depth < 50`, guarantees that the query finishes. It does not make it right:
  until the limit, every lap of the loop adds another slice of the same accounts.
- **A path check** makes it right. Carry the route as text, `'/OKF/OFT/ADZ/'`, extend it with
  `w.path || o.owned_id || '/'`, and refuse any step where `instr(w.path, '/' || o.owned_id || '/') > 0`.
  The slashes on both sides matter: without them, `'E1'` would be found inside `'E12'`.

PostgreSQL 14 has a `CYCLE` clause that does this bookkeeping for you; SQLite does not.

## The caveat

A look-through total is the family's share of the accounts this firm manages. It cannot see a company's
buildings, its other bank accounts or its debts, and a query that finishes quickly on a register with a
loop in it has proved only that it finishes.
