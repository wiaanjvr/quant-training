from pathlib import Path

from qcheck import CheckFailed, check, expect

OLD = "account,ticker,quantity,price\nokafor_trust,HLX,15000,84.20\n"

NOT_HIDDEN = (
    "Clean-up must not hide the failure. `__exit__` should return False (or nothing), and a generator "
    "that catches the error at its `yield` must raise it again. A job that crashed has to look as if it "
    "crashed."
)


class Crash(Exception):
    """The error the checks raise inside a block, standing in for last night's bad row."""


def manager(s, what, name, *args):
    """Build one of the player's context managers, with a readable failure if it is not one."""
    function = s.fn(name)
    try:
        made = function(*args)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not (hasattr(made, "__enter__") and hasattr(made, "__exit__")):
        raise CheckFailed(
            f"`{what}` gave {made!r}, which cannot be used in a `with` statement. A context manager is an "
            "object with `__enter__` and `__exit__`, or a generator function under `@contextmanager`."
        )
    return made


def fresh(*names):
    """Remove files left by an earlier check."""
    for name in names:
        Path(name).unlink(missing_ok=True)


def crash_inside(made, what, before_crash=None):
    """Run a block that raises Crash inside the manager. Returns only if that same Crash came out."""
    error = Crash("row 4,012 has no price")
    try:
        with made as value:
            if before_crash is not None:
                before_crash(value)
            raise error
    except Crash as caught:
        expect.true(caught is error, f"A different error came out of `with {what}:` than the one raised inside it.")
        return
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"A block inside `with {what}:` raised Crash, but what came out was {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    raise CheckFailed(
        f"An error raised inside `with {what}:` vanished: the `with` statement ended as if the block had "
        "succeeded. " + NOT_HIDDEN
    )


def call(s, what, name, *args):
    function = s.fn(name)
    try:
        return function(*args)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


@check("LockFile: the lock exists inside the block and is gone after it", concept="py.context_managers")
def lock_held(s):
    fresh("job.lock")
    what = 'LockFile("job.lock")'
    made = manager(s, what, "LockFile", "job.lock")
    expect.true(not Path("job.lock").exists(), f"`{what}` created the lock file before the block was entered.")
    try:
        with made:
            inside = Path("job.lock").exists()
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`with {what}:` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.true(inside, f"Inside `with {what}:` the file job.lock should exist, but it does not.")
    expect.true(not Path("job.lock").exists(), f"After `with {what}:` finished, job.lock is still there.")


@check(
    "LockFile: the lock is released when the block raises, and the error still reaches the caller",
    category="edge",
    concept="py.context_managers",
    feedback="This is last night's incident. `__exit__` is called however the block ends, so the release "
    "belongs there and nowhere else.",
)
def lock_released_on_error(s):
    fresh("job.lock")
    what = 'LockFile("job.lock")'
    crash_inside(manager(s, what, "LockFile", "job.lock"), what)
    expect.true(
        not Path("job.lock").exists(),
        f"A block inside `with {what}:` raised, and job.lock is still there. The next job will wait for ever.",
    )


@check(
    "LockFile: a lock that is already held is refused, and the holder keeps it",
    category="edge",
    concept="py.context_managers",
    feedback="When `__enter__` raises, the block does not run and `__exit__` is not called, so a job that "
    "never got the lock cannot release it. Code that removes the file after a failed attempt to create it "
    "deletes the lock of the job that is still running.",
)
def lock_refused(s):
    fresh("job.lock")
    Path("job.lock").write_text("held by the overnight valuation\n")
    what = 'LockFile("job.lock")'
    made = manager(s, what, "LockFile", "job.lock")
    entered = False
    try:
        with made:
            entered = True
    except FileExistsError:
        pass
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"job.lock already existed, so `with {what}:` should raise FileExistsError, but it raised "
            f"{type(exc).__name__}: {exc}"
        ) from None
    else:
        raise CheckFailed(f"job.lock already existed, but `with {what}:` did not raise FileExistsError.")
    expect.true(not entered, "The block ran even though the lock was held by another job.")
    expect.true(
        Path("job.lock").exists(),
        "A second job was refused the lock, and then the lock file disappeared. The job that holds it is "
        "still running.",
    )
    expect.equal(Path("job.lock").read_text(), "held by the overnight valuation\n", what="the contents of the other job's lock file")
    fresh("job.lock")


@check("atomic_write: the new contents replace the old only when the block completes", concept="py.contextlib")
def atomic_success(s):
    fresh("book.csv", "book.csv.tmp")
    Path("book.csv").write_text(OLD)
    what = 'atomic_write("book.csv")'
    seen = {}
    try:
        with manager(s, what, "atomic_write", "book.csv") as handle:
            expect.true(
                hasattr(handle, "write"),
                f"`with {what} as handle:` should give the block a file to write to, but it gave {handle!r}.",
            )
            handle.write("account,ticker,quantity,price\n")
            handle.write("okafor_trust,HLX,15500,85.10\n")
            seen["during"] = Path("book.csv").read_text()
            seen["handle"] = handle
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`with {what} as handle:` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.true(
        seen["during"] == OLD,
        "While the block was still writing, book.csv had already changed. Write to the temporary file and "
        "rename it over book.csv only at the end.",
    )
    expect.equal(
        Path("book.csv").read_text(),
        "account,ticker,quantity,price\nokafor_trust,HLX,15500,85.10\n",
        what="the contents of book.csv after the block",
    )
    expect.true(seen["handle"].closed, "The file the block wrote to was still open after the block ended.")
    expect.true(not Path("book.csv.tmp").exists(), "book.csv.tmp is still there after a successful write.")


@check(
    "atomic_write: a block that raises leaves the old file intact and no temporary file",
    category="edge",
    concept="py.contextlib",
    feedback="An exception in the block is raised inside your generator at the `yield`. Whatever must "
    "happen on that path, closing and deleting the temporary file, has to be in `finally` (or in an "
    "`except` that raises again), and the rename must happen only when the block completed.",
)
def atomic_failure(s):
    fresh("book.csv", "book.csv.tmp")
    Path("book.csv").write_text(OLD)
    what = 'atomic_write("book.csv")'
    seen = {}

    def half_write(handle):
        seen["handle"] = handle
        handle.write("account,ticker,quantity,price\n")
        handle.write("okafor_trust,HLX,155")

    crash_inside(manager(s, what, "atomic_write", "book.csv"), what, half_write)
    expect.true(
        Path("book.csv").exists() and Path("book.csv").read_text() == OLD,
        "The block raised half-way through, and book.csv no longer holds yesterday's contents.",
    )
    expect.true(not Path("book.csv.tmp").exists(), "The block raised, and book.csv.tmp was left behind.")
    expect.true(seen["handle"].closed, "The block raised, and the file it was writing to is still open.")


@check("atomic_write: a file that did not exist is created whole, or not at all", category="edge", concept="py.contextlib")
def atomic_new_file(s):
    fresh("new_book.csv", "new_book.csv.tmp")
    what = 'atomic_write("new_book.csv")'
    crash_inside(manager(s, what, "atomic_write", "new_book.csv"), what, lambda handle: handle.write("half a li"))
    expect.true(not Path("new_book.csv").exists(), "The block raised, yet new_book.csv was created.")
    expect.true(not Path("new_book.csv.tmp").exists(), "The block raised, and new_book.csv.tmp was left behind.")
    try:
        with manager(s, what, "atomic_write", "new_book.csv") as handle:
            handle.write("account,ticker,quantity,price\n")
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`with {what} as handle:` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.equal(Path("new_book.csv").read_text(), "account,ticker,quantity,price\n", what="the contents of new_book.csv")


@check("write_holdings: every line is written, under the lock", concept="py.context_managers")
def writes_under_lock(s):
    fresh("book.csv", "book.csv.tmp", "book.csv.lock")
    Path("book.csv").write_text(OLD)
    seen = {}

    def lines():
        yield "account,ticker,quantity,price"
        seen["locked"] = Path("book.csv.lock").exists()
        seen["during"] = Path("book.csv").read_text()
        yield "okafor_trust,HLX,15500,85.10"
        yield "okafor_trust,ORB,42000,52.30"

    what = 'write_holdings("book.csv", lines)'
    call(s, what, "write_holdings", "book.csv", lines())
    expect.true(seen, f"`{what}` never read the lines it was given.")
    expect.true(seen["locked"], "While the lines were being written, book.csv.lock did not exist.")
    expect.true(seen["during"] == OLD, "book.csv changed before the last line had been written.")
    expect.equal(
        Path("book.csv").read_text(),
        "account,ticker,quantity,price\nokafor_trust,HLX,15500,85.10\nokafor_trust,ORB,42000,52.30\n",
        what="the contents of book.csv",
    )
    expect.true(not Path("book.csv.lock").exists(), f"After `{what}` returned, book.csv.lock is still there.")
    expect.true(not Path("book.csv.tmp").exists(), f"After `{what}` returned, book.csv.tmp is still there.")


@check(
    "write_holdings: a crash half-way leaves yesterday's file, no lock and no temporary file",
    category="edge",
    concept="py.context_managers",
    feedback="This is the whole of last night in one call: the source of the lines fails at row three. "
    "Both context managers must unwind, the write first and then the lock, and the error must still "
    "arrive.",
)
def crash_half_way(s):
    fresh("book.csv", "book.csv.tmp", "book.csv.lock")
    Path("book.csv").write_text(OLD)
    error = Crash("row 3 has no price")

    def lines():
        yield "account,ticker,quantity,price"
        yield "okafor_trust,HLX,15500,85.10"
        raise error

    what = 'write_holdings("book.csv", lines_that_fail_at_row_three)'
    try:
        s.fn("write_holdings")("book.csv", lines())
    except Crash as caught:
        expect.true(caught is error, "A different error came out than the one the lines raised.")
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` should let the Crash through, but it raised {type(exc).__name__}: {exc}") from None
    else:
        raise CheckFailed(f"The source of the lines raised an error, but `{what}` returned as if it had succeeded. " + NOT_HIDDEN)
    expect.true(Path("book.csv").read_text() == OLD, "After the crash, book.csv no longer holds yesterday's contents.")
    expect.true(not Path("book.csv.lock").exists(), "After the crash, book.csv.lock is still there.")
    expect.true(not Path("book.csv.tmp").exists(), "After the crash, book.csv.tmp is still there.")


@check(
    "write_holdings: when another job holds the lock, nothing is written and nothing is removed",
    category="edge",
    concept="py.context_managers",
    feedback="Take the lock before anything else. `with LockFile(...), atomic_write(...) as handle:` "
    "enters from left to right, so if the lock is refused the write never starts.",
)
def lock_comes_first(s):
    fresh("book.csv", "book.csv.tmp", "book.csv.lock")
    Path("book.csv").write_text(OLD)
    Path("book.csv.lock").write_text("held by the overnight valuation\n")
    asked = []

    def lines():
        asked.append(1)
        yield "account,ticker,quantity,price"

    what = 'write_holdings("book.csv", lines)'
    try:
        s.fn("write_holdings")("book.csv", lines())
    except FileExistsError:
        pass
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"book.csv.lock was held by another job, so `{what}` should raise FileExistsError, but it raised "
            f"{type(exc).__name__}: {exc}"
        ) from None
    else:
        raise CheckFailed(f"book.csv.lock was held by another job, but `{what}` went ahead.")
    expect.true(Path("book.csv").read_text() == OLD, "book.csv was changed although the lock was held by another job.")
    expect.true(Path("book.csv.lock").exists(), "The other job's lock was removed.")
    expect.true(not Path("book.csv.tmp").exists(), "book.csv.tmp was left behind although the lock was never obtained.")
    expect.true(not asked, "The lines were read before the lock had been obtained.")
    fresh("book.csv.lock")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.contextlib",
    feedback="A hidden case runs the job several times in a row: a failure followed by a success, and a "
    "success followed by a failure, with a different kind of error each time and once with no lines at "
    "all. Each run must leave nothing behind that the next run trips over, the error that comes out must "
    "be the one that went in, and an empty set of lines is a valid, empty file.",
)
def repeated_runs(s):
    fresh("ledger.csv", "ledger.csv.tmp", "ledger.csv.lock")
    Path("ledger.csv").write_text("first\n")
    write = s.fn("write_holdings")

    def failing(error):
        yield "partial"
        raise error

    for error in (KeyError("price"), ZeroDivisionError("weights sum to zero")):
        try:
            write("ledger.csv", failing(error))
        except type(error) as caught:
            expect.true(caught is error, "a different error")
        else:
            raise CheckFailed("the error vanished")
        expect.equal(Path("ledger.csv").read_text(), "first\n", what="the file")
        expect.true(not Path("ledger.csv.lock").exists() and not Path("ledger.csv.tmp").exists(), "left behind")
    write("ledger.csv", ["second", "third"])
    expect.equal(Path("ledger.csv").read_text(), "second\nthird\n", what="the file")
    write("ledger.csv", iter([]))
    expect.equal(Path("ledger.csv").read_text(), "", what="the file")
    expect.true(not Path("ledger.csv.lock").exists() and not Path("ledger.csv.tmp").exists(), "left behind")
    with manager(s, "LockFile(...)", "LockFile", "ledger.csv.lock"):
        try:
            with manager(s, "LockFile(...)", "LockFile", "ledger.csv.lock"):
                raise CheckFailed("entered twice")
        except FileExistsError:
            pass
        expect.true(Path("ledger.csv.lock").exists(), "outer lock lost")
    expect.true(not Path("ledger.csv.lock").exists(), "left behind")
