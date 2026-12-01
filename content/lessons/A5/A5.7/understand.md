# Transactions

At 06:52 on Monday the trade loader booked Friday's purchase for the Nkosi Family Trust: 9,240 Kelso Gas
Networks at R216.51. It took R2,000,552.40 out of the trust's cash, and then the process died. The shares
never arrived. Until Dev found it at nine, the trust's statement showed two million rand gone and nothing
to show for it. A trade is not one write but several, and between them the database holds a state that was
never true. A **transaction** makes the several writes one.

## BEGIN, COMMIT, ROLLBACK

```sql
BEGIN;
UPDATE cash_balances SET balance = balance - 2000552.40 WHERE account_id = 'ACC0021';
UPDATE positions SET quantity = quantity + 9240 WHERE account_id = 'ACC0021' AND ticker = 'KGN';
COMMIT;
```

Between `BEGIN` and `COMMIT` your changes are visible to your own connection and to nobody else. `COMMIT`
makes all of them permanent at once; `ROLLBACK` throws all of them away. Outside `BEGIN`, SQLite is in
**autocommit** mode: every statement is its own transaction and is committed the moment it finishes. That
is what the old loader did, so the debit was safely on disk before the credit was even attempted.

When a statement fails, for example on a `CHECK` or `FOREIGN KEY` constraint, SQLite undoes **that
statement only**. Earlier statements in the transaction are still pending, and the transaction is still
open. Nothing rolls back by itself while the connection lives: the script or program must decide.

| Where | What happens after a failed statement inside BEGIN |
|---|---|
| The workstation, or `sqlite3 -bail` | The script stops. The open transaction is never committed, and SQLite rolls it back when the connection closes. |
| The `sqlite3` shell without `-bail` | The shell carries on. A later `COMMIT` commits the statements that did succeed: half a trade. |
| PostgreSQL | The whole transaction is marked failed; it refuses further statements until `ROLLBACK`. |

If a process dies outright, no code runs at all. SQLite's journal still holds the old pages, and the next
connection to open the file rolls the unfinished transaction back.

## ACID

| | Guarantee | In the loader |
|---|---|---|
| **Atomicity** | All of a transaction's writes happen, or none do | cash, position and trade log move together |
| **Consistency** | Constraints hold whenever a transaction commits | `balance >= 0`, every ticker is a known security |
| **Isolation** | Others do not see a transaction's work until it commits | the advisers' screen shows the old balance, then the new one, never half |
| **Durability** | Once `COMMIT` returns, the change survives a crash | a booked trade stays booked |

SQLite lets one connection write at a time, so its transactions are fully isolated. PostgreSQL defaults to
`READ COMMITTED`, which you will meet when two loaders run at once.

**What atomicity does not do.** It does not make a wrong trade right: a transaction that books 92,400
shares instead of 9,240 commits them atomically. And an `UPDATE` whose `WHERE` matches no row is not an
error. If the account has no cash row, the debit changes nothing, the credit succeeds, and the client gets
the shares for free. Check what each statement did before you commit.

## The safe pattern in Python

Python's `sqlite3` module has its own ideas about transactions. By default it opens one silently before
`INSERT`, `UPDATE` and `DELETE` and waits for you to call `commit()`. `executescript()` commits whatever is
pending before it runs. Take control instead, so that the SQL you read is the SQL that runs:

```python
import sqlite3

connection = sqlite3.connect(path, isolation_level=None)   # Python issues no BEGIN or COMMIT of its own
connection.execute("PRAGMA foreign_keys = ON")              # SQLite enforces them only when asked, per connection
try:
    connection.execute("BEGIN")
    cursor = connection.execute(
        "UPDATE cash_balances SET balance = balance + ? WHERE account_id = ?", (amount, account_id)
    )
    if cursor.rowcount != 1:
        raise ValueError(f"no cash balance for {account_id}")
    ...                                                     # the position and the trade log
    connection.execute("COMMIT")
except Exception:
    if connection.in_transaction:
        connection.execute("ROLLBACK")
    raise
finally:
    connection.close()
```

The `?` placeholders pass values safely; `cursor.rowcount` is the number of rows the statement changed;
`connection.in_transaction` says whether a transaction is open. `PRAGMA foreign_keys` is ignored inside a
transaction, so it comes before `BEGIN`. `with connection:` commits or rolls back for you, but it does not
close the connection and does not itself begin anything. Python 3.12's `autocommit=False` keeps a
transaction always open. Both work if you know them; the pattern above hides nothing.

## Upserts: loads you can run twice

A load that fails at 06:52 will be run again at 07:10. Plain `INSERT` fails the second time on the primary
key. `INSERT OR REPLACE`, an SQLite extension, deletes the old row and inserts a new one, so every column
the load did not supply goes back to its default: a compliance restriction on the position disappears. An
**upsert** updates the row in place:

```sql
INSERT INTO positions (account_id, ticker, quantity)
VALUES ('ACC0035', 'BKL', 3000)
ON CONFLICT (account_id, ticker) DO UPDATE SET quantity = excluded.quantity
WHERE positions.quantity <> excluded.quantity;
```

`excluded` is the row that would have been inserted. The conflict target must be a primary key or `UNIQUE`
constraint. SQLite tests `CHECK` and `NOT NULL` on that row *before* it looks for a conflict, so an upsert
that inserts a negative quantity to reduce a position fails even when the position exists: reduce it
with an `UPDATE`. The optional `WHERE` skips rows that would not change. `ON CONFLICT (...) DO NOTHING` keeps the
existing row. PostgreSQL uses the same syntax; SQL Server and Oracle use `MERGE`. In SQLite, an upsert fed
by `INSERT ... SELECT` needs a `WHERE` on the `SELECT`, even `WHERE true`, or the parser misreads `ON`.

An upsert makes a reload safe only when the row carries **state**. `SET quantity = excluded.quantity`
gives the same book however often it runs. `SET quantity = quantity + excluded.quantity` applies a
**change**, and every rerun applies it again. Changes such as trades are made repeatable by recording each
one's key: book the trade only if `INSERT INTO trade_log ... ON CONFLICT (trade_id) DO NOTHING` inserted a
row.

## The caveat

A transaction guarantees that the book never shows half of something. It cannot tell you that the whole
of it was right. The constraints you declared, and the checks you make before `COMMIT`, are what stand
between a wrong trade and a client's statement.
