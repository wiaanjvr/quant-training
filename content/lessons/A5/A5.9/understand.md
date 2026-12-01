# ETL, ELT and batch pipelines

On Wednesday the morning load fell over after it had written the custodian's positions. Dev ran it again,
the rows went in a second time, and Naledi's exposure report showed every client owning twice what they
own. Dev now deletes rows by hand before he dares to re-run anything. The fault is not in his SQL. It is
that the job has no idea what it has already done, so running it twice is a different act from running
it once. This lesson is about building loads for which those two acts are the same.

## ETL or ELT

Every pipeline **extracts** data from a source, **transforms** it (types, cleaning, joins, rules) and
**loads** it into a target. The question is where the transforming happens.

| | ETL | ELT |
|---|---|---|
| Order | transform in code, then load clean rows | load the raw data, then transform in the database with SQL |
| Kept | only what passed | everything that arrived, plus the clean result |
| Suits | data that must be cleaned or masked before it may be stored at all; small feeds; logic that needs Python | a capable database; rules that change; disputes that need the original |

The ingestion script you wrote in A1.B2 was ETL: Python decided, and only clean rows were written. ELT
lands the file as text and validates it in SQL, so that when a rule is corrected, or the custodian disputes
a reject, the original is still there to re-run. Many firms do both: mask in code, then land and transform.

## Stages you can look at

A pipeline is easier to trust when each stage leaves a table behind:

1. **Land**: the lines exactly as they arrived, with their line numbers.
2. **Validate**: whole-file checks (the trailer's row count and control total), then row checks; refusals
   go to a rejects table with a reason.
3. **Transform and publish**: typed rows replace what the reports read.

When something is wrong, you can ask each table in turn where it went wrong, instead of re-running the
job with print statements.

## Idempotent batches

An operation is **idempotent** when doing it twice has the same effect as doing it once. A load becomes
idempotent when every row belongs to a named **batch** (here the file's `as_of` date) and loading a batch
*replaces* it:

```python
import sqlite3

conn = sqlite3.connect("positions.db")
try:
    with conn:  # one transaction: commit at the end of the block, roll back if it raises
        conn.execute("DELETE FROM positions WHERE as_of = ?", (as_of,))
        conn.executemany("INSERT INTO positions VALUES (?, ?, ?, ?, ?, ?)", rows)
        conn.execute(
            """INSERT INTO load_log (batch_id, source_file, rows_loaded, loaded_at) VALUES (?, ?, ?, ?)
               ON CONFLICT (batch_id) DO UPDATE SET rows_loaded = excluded.rows_loaded,
                                                    loaded_at = excluded.loaded_at""",
            (as_of, name, len(rows), stamp),
        )
finally:
    conn.close()
```

Delete-and-reload only works inside **one transaction** (A5.7). If the delete commits and the inserts
fail, the day has vanished; if the inserts commit and the log fails, the log lies. Two other ways to make
a batch idempotent:

- **Upsert** on a natural key (`INSERT ... ON CONFLICT (transaction_id) DO UPDATE`). Right for records
  with their own identity, such as transactions. Wrong on its own for a *snapshot*: a position sold
  overnight is missing from today's file, and an upsert never removes it.
- **A load log**, one row per batch, written in the same transaction as the data. It is how the pipeline,
  and Dev, know what has been loaded, and it must never disagree with the table it describes.

## Python's `sqlite3` and transactions

Four behaviours to know before you rely on a transaction:

- `with conn:` commits or rolls back, but does **not** close the connection (close it in `finally`) and
  does not begin anything. In the default mode Python begins the transaction silently at the first
  `INSERT`, `UPDATE` or `DELETE`, so the block above is one transaction. With `isolation_level=None`, as
  in A5.7, nothing is begun for you: write `BEGIN` yourself, or every statement commits on its own.
- `conn.executescript(...)` commits any open transaction before it runs. Create tables first, outside.
- pandas' `DataFrame.to_sql` **commits by itself**. A `DELETE` followed by `to_sql` is two transactions,
  whatever block surrounds it.
- An ordinary SQLite table stores `'#VALUE!'` in an `INTEGER` column without complaint, and
  `CAST('n/a' AS INTEGER)` is `0`, not an error. Convert and validate yourself, or declare the table
  `STRICT`. PostgreSQL would refuse both.

## Incremental loads

Copying a whole source every night grows with history. An **incremental load** keeps a **high-water
mark**, the largest key it has loaded, and asks only for rows above it:

```sql
SELECT * FROM transactions WHERE transaction_id > :mark ORDER BY transaction_id;
```

The rows and the new mark are committed together; otherwise a failure between the two either skips rows
for ever or loads them twice. The mark must follow the order in which rows are *created*. Dates do not: a
dividend booked on Tuesday for Friday is dated before a date-based mark and is never seen. An id issued in
sequence does, and so does a load timestamp. Text ids compare correctly only at a fixed width
(`'T999999' > 'T1000000'` as text).

A **backfill** repairs history: it treats a date range as a batch and delete-and-reloads it from the
source. It leaves the mark alone, and if it brings in rows above the mark, the next increment's upsert
makes the overlap harmless.

## What this does not give you

An idempotent pipeline guarantees that running it again cannot double or drop anything. It does not
guarantee that what it loaded is true. A wrong quantity in the custodian's file is loaded faithfully every
time. Checking content against something independent is the next lesson.
