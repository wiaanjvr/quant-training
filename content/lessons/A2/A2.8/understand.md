# Context managers: resources that always close

Last night's valuation job opened the holdings file, wrote half of it and died on a row with no price. It
left three things behind: half a file, a lock file telling every other job to keep out, and no explanation.
The morning load found the lock and stopped. Dev lost two hours discovering that the lock belonged to a job
that had been dead since midnight.

The job's author knew the file had to be closed and the lock removed. The lines that did so were below the
line that crashed. This lesson is about making the release of a resource impossible to skip.

## `with` is `try/finally`, packaged

A resource has two ends: open and close, lock and unlock, begin and commit. `try/finally` from A1.6
guarantees the second end:

```python
handle = open("holdings.csv", "w")
try:
    write_rows(handle)
finally:
    handle.close()        # runs whether write_rows returned or raised
```

It works, and it relies on every author remembering to write it. A **context manager** moves the guarantee
into the object, and `with` invokes it:

```python
with open("holdings.csv", "w") as handle:
    write_rows(handle)
# closed here, on every way out of the block: the end, an exception, a return
```

You have typed this since A1.7. Here is what it does.

## The protocol: `__enter__` and `__exit__`

`with manager as name:` calls `manager.__enter__()` and binds whatever it returns to `name`. When the block
ends, **however it ends**, Python calls `manager.__exit__(exc_type, exc, tb)`. After a clean block all three
arguments are `None`. After an exception they describe it.

```python
class Timer:
    """Measure how long a block takes, in seconds."""

    def __enter__(self):
        self.started = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.seconds = time.perf_counter() - self.started
        return False

with Timer() as timer:
    revalue_portfolios()
print(timer.seconds)       # set even if the block raised
```

What `__exit__` returns decides the fate of an exception:

| `__exit__` returns | An exception raised in the block |
|---|---|
| `False`, or `None` (no `return`) | carries on to the caller, after the clean-up |
| `True` | is **swallowed**: execution resumes after the `with` |

Return a true value only for an error you have decided, by name, to tolerate. A manager that swallows
everything turns every crash into silence.

`with first() as a, second() as b:` enters left to right and exits right to left, exactly like two nested
blocks, so an error from entering `second` is seen by `first`. If an `__enter__` raises, the block does not
run and that manager's `__exit__` is not called: it acquired nothing, so it has nothing to release.

## `contextlib.contextmanager`: one function, one `yield`

Most context managers are a few lines before and a few lines after. `contextlib` lets you write them as a
generator function (A2.7) under a decorator (A2.6):

```python
from contextlib import contextmanager

@contextmanager
def valued_as_of(settings, date):
    previous = settings["as_of"]
    settings["as_of"] = date           # the temporary change
    try:
        yield settings                 # the block runs here; `as` receives this value
    finally:
        settings["as_of"] = previous   # undone on every way out
```

Everything before the `yield` is `__enter__`. The block runs while the generator is frozen at the `yield`.
An exception in the block is **raised at the `yield`**, which is why the `try/finally` matters: without it
the lines after `yield` are skipped on exactly the occasions they exist for. Catching the exception there
and not re-raising it swallows it, like returning `True`.

## Where the guarantee earns its keep

**Files that are never half-written.** Write to a temporary file and rename it over the real one only when
the block succeeds. `Path(temporary).replace(path)` is a single step: a reader sees the old file or the new
one, never part of each.

**Database transactions.** A `sqlite3` connection is a context manager for a *transaction*:

```python
with conn:
    conn.execute(DEBIT_CASH)
    conn.execute(CREDIT_SETTLEMENT)
# both committed or, if either raised, both rolled back
```

The money leaves one account and arrives in the other, or neither happens. Notice what this `__exit__` does
**not** do: it does not close the connection. `with` promises whatever the object's `__exit__` implements
and no more. `contextlib.closing(conn)` is the manager that closes.

**Temporary changes**, as in `valued_as_of`: a crash cannot leave the live book holding a what-if date.

Two more tools from `contextlib`. `suppress(FileNotFoundError)` is a ready-made manager that swallows one
named exception, for clean-up that may find nothing to clean. `ExitStack` is for when the number of
resources is known only at run time: call `stack.enter_context(open(path))` in a loop, and when the stack's
block ends every file is closed, last opened first.

## What `with` does not promise

Clean-up runs while Python is still running. A power cut or a killed process runs nothing, which is why it
is the rename, not the `finally`, that keeps the holdings file whole. And releasing a resource is not the
same as succeeding: after an exception the file is closed and the lock is gone, but the job still failed,
and somebody still has to be told.
