import sqlite3
from pathlib import Path

from qcheck import CheckFailed, check, expect

from vh import ledger

ACCOUNTS = {
    "okafor_cash": 250_000_000,
    "okafor_settlement": 0,
    "lindqvist_cash": 80_000_000,
    "lindqvist_settlement": 1_250_000,
}

UNIT = (
    "`with conn:` on a `sqlite3` connection commits if its block completes and rolls back if it raises. "
    "Postings made outside such a block are neither committed nor undone when something fails."
)


class Crash(Exception):
    """The error the checks raise on purpose."""


def new_ledger(name):
    """A fresh ledger file with the four test accounts, committed and closed."""
    for leftover in (name, name + "-journal"):
        Path(leftover).unlink(missing_ok=True)
    conn = ledger.connect(name)
    with conn:
        for account, cents in ACCOUNTS.items():
            ledger.open_account(conn, account, cents)
    conn.close()
    return name


def committed(path):
    """The balances a separate connection can see: what has really been committed."""
    conn = sqlite3.connect(path, timeout=0.5)
    try:
        return dict(conn.execute("SELECT name, balance_cents FROM accounts"))
    except sqlite3.OperationalError as exc:
        raise CheckFailed(
            f"The ledger could not be read afterwards ({exc}). A connection that was never closed, or a "
            "transaction that was never finished, is still holding it."
        ) from None
    finally:
        conn.close()


def is_closed(conn):
    try:
        conn.execute("SELECT 1")
    except sqlite3.ProgrammingError:
        return True
    return False


def manager(s, what, *args):
    function = s.fn("open_ledger")
    try:
        made = function(*args)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not (hasattr(made, "__enter__") and hasattr(made, "__exit__")):
        raise CheckFailed(
            f"`{what}` gave {made!r}, which cannot be used in a `with` statement. A context manager is an "
            "object with `__enter__` and `__exit__`, or a generator function under `@contextmanager`."
        )
    return made


def call(s, what, name, *args, **kwargs):
    """Call a player function without copying its arguments: a connection cannot be copied."""
    function = s.fn(name)
    try:
        return function(*args, **kwargs)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def expect_balances(path, expected, when):
    actual = committed(path)
    for account, cents in expected.items():
        expect.true(
            actual.get(account) == cents,
            f"{when}, the committed balance of {account} should be {cents:,} cents, but it is {actual.get(account):,}.",
        )


class Watch:
    """Record every connection opened while the block runs."""

    def __enter__(self):
        self.opened = []
        self.real = sqlite3.connect

        def connect(*args, **kwargs):
            conn = self.real(*args, **kwargs)
            self.opened.append(conn)
            return conn

        sqlite3.connect = connect
        return self

    def __exit__(self, exc_type, exc, tb):
        sqlite3.connect = self.real
        return False


@check("open_ledger gives the block an open connection and closes it afterwards", concept="py.contextlib")
def ledger_opens(s):
    path = new_ledger("check_opens.db")
    what = 'open_ledger("check_opens.db")'
    try:
        with manager(s, what, path) as conn:
            expect.true(
                isinstance(conn, sqlite3.Connection),
                f"`with {what} as conn:` should give the block a sqlite3 connection, but it gave {conn!r}.",
            )
            inside = ledger.balance(conn, "okafor_cash")
            kept = conn
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`with {what} as conn:` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.equal(inside, 250_000_000, what='ledger.balance(conn, "okafor_cash") inside the block')
    expect.true(is_closed(kept), f"After `with {what}:` finished, the connection is still open.")


@check(
    "open_ledger closes the connection when the block raises, and the error still reaches the caller",
    category="edge",
    concept="py.context_managers",
    feedback="An exception in the block is raised inside your generator at the `yield`. Close the "
    "connection in `finally`, so that it runs on every way out, and do not catch the error.",
)
def ledger_closes_on_error(s):
    path = new_ledger("check_closes.db")
    what = 'open_ledger("check_closes.db")'
    error = Crash("the valuation failed")
    kept = []
    try:
        with manager(s, what, path) as conn:
            kept.append(conn)
            raise error
    except Crash as caught:
        expect.true(caught is error, "A different error came out of the block than the one raised inside it.")
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"The block raised Crash, but what came out was {type(exc).__name__}: {exc}") from None
    else:
        raise CheckFailed(
            f"An error raised inside `with {what}:` vanished: the `with` statement ended as if the block had succeeded."
        )
    expect.true(is_closed(kept[0]), f"The block inside `with {what}:` raised, and the connection is still open.")


@check(
    "transfer moves the money and commits it",
    concept="py.context_managers",
    feedback="A posting is provisional until its transaction is committed. The check reads the balances "
    "through a second connection, which sees only committed work. " + UNIT,
)
def transfer_commits(s):
    path = new_ledger("check_transfer.db")
    conn = ledger.connect(path)
    try:
        call(s, 'transfer(conn, "okafor_cash", "okafor_settlement", 50_000_000)', "transfer", conn, "okafor_cash", "okafor_settlement", 50_000_000)
        expect_balances(
            path,
            {"okafor_cash": 200_000_000, "okafor_settlement": 50_000_000, "lindqvist_cash": 80_000_000},
            "After a transfer of 50,000,000 cents from okafor_cash to okafor_settlement",
        )
    finally:
        conn.close()


@check(
    "transfer changes nothing when either posting fails",
    category="edge",
    concept="py.exceptions",
    feedback="One of these transfers fails on the account the money comes from and the other on the "
    "account it goes to, so whichever posting you make first, one failure arrives after money has "
    "already moved. " + UNIT,
)
def transfer_rolls_back(s):
    path = new_ledger("check_rollback.db")
    conn = ledger.connect(path)
    transfer = s.fn("transfer")
    try:
        for what, source, target, amount, error in [
            ('transfer(conn, "okafor_cash", "okafor_setlement", 50_000_000)', "okafor_cash", "okafor_setlement", 50_000_000, KeyError),
            ('transfer(conn, "okafor_cash", "okafor_settlement", 300_000_000)', "okafor_cash", "okafor_settlement", 300_000_000, ValueError),
        ]:
            try:
                transfer(conn, source, target, amount)
            except error:
                pass
            except Exception as exc:  # noqa: BLE001
                raise CheckFailed(
                    f"`{what}` should let the ledger's {error.__name__} through, but it raised {type(exc).__name__}: {exc}"
                ) from None
            else:
                raise CheckFailed(
                    f"`{what}` cannot be booked, and the ledger raised {error.__name__}, but `transfer` returned as if "
                    "it had succeeded. A failed transfer must not be hidden from its caller."
                )
            for account in ("okafor_cash", "okafor_settlement"):
                seen = ledger.balance(conn, account)
                expect.true(
                    seen == ACCOUNTS[account],
                    f"`{what}` failed, yet on the same connection {account} now shows {seen:,} cents instead of "
                    f"{ACCOUNTS[account]:,}. Half of the transfer is still in place.",
                )
            expect_balances(path, ACCOUNTS, f"After `{what}` failed")
    finally:
        conn.close()


@check(
    "A transactional function keeps its own name and docstring",
    category="quality",
    concept="py.functools_wraps",
    feedback="A decorator returns its wrapper in place of the original function. Without "
    "`functools.wraps(function)` on the wrapper, every decorated function reports the wrapper's name and "
    "loses its docstring, and Ingrid's audit log from A2.6 records forty functions all called `wrapper`.",
)
def keeps_identity(s):
    transactional = s.fn("transactional")

    def sweep(conn, account):
        """Move the whole balance of an account to its settlement account."""
        return account

    try:
        wrapped = transactional(sweep)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`transactional(sweep)` raised {type(exc).__name__}: {exc}") from None
    expect.true(callable(wrapped), f"`transactional(sweep)` should give back a function, but it gave {wrapped!r}.")
    expect.equal(getattr(wrapped, "__name__", None), "sweep", what="transactional(sweep).__name__")
    expect.equal(
        getattr(wrapped, "__doc__", None),
        "Move the whole balance of an account to its settlement account.",
        what="transactional(sweep).__doc__",
    )
    expect.equal(getattr(s.fn("transfer"), "__name__", None), "transfer", what="transfer.__name__")


@check(
    "transactional commits or rolls back everything the function posted, and passes its result on",
    concept="py.decorators",
    feedback="The wrapper should call the original function inside `with conn:` and return what it "
    "returns, passing every argument through, keyword arguments included. " + UNIT,
)
def decorator_is_a_transaction(s):
    transactional = s.fn("transactional")
    path = new_ledger("check_decorator.db")

    def charge_fees(conn, accounts, fee_cents=0, fail=False):
        """Take a fee from each account and return the total taken, in cents."""
        for account in accounts:
            ledger.post(conn, account, -fee_cents)
        if fail:
            raise Crash("the fee schedule is out of date")
        return fee_cents * len(accounts)

    charge = transactional(charge_fees)
    conn = ledger.connect(path)
    try:
        try:
            total = charge(conn, ["okafor_cash", "lindqvist_cash"], fee_cents=125_000)
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(
                f"Calling a transactional function with a keyword argument raised {type(exc).__name__}: {exc}"
            ) from None
        expect.equal(total, 250_000, what="the return value of the decorated function")
        expect_balances(
            path,
            {"okafor_cash": 249_875_000, "lindqvist_cash": 79_875_000},
            "After a transactional function charged 125,000 cents to two accounts",
        )
        try:
            charge(conn, ["okafor_cash", "lindqvist_cash"], fee_cents=125_000, fail=True)
        except Crash:
            pass
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(
                f"The decorated function raised Crash, but what came out was {type(exc).__name__}: {exc}"
            ) from None
        else:
            raise CheckFailed("The decorated function raised an error, and the decorator hid it.")
        expect.equal(ledger.balance(conn, "okafor_cash"), 249_875_000, what="okafor_cash after a transactional function raised")
        expect_balances(
            path,
            {"okafor_cash": 249_875_000, "lindqvist_cash": 79_875_000},
            "After a transactional function posted to two accounts and then raised",
        )
    finally:
        conn.close()


@check(
    "settle books what it can, records what it cannot, and reads its instructions once",
    concept="py.context_managers",
    feedback="Each instruction is its own transaction: a failure rolls back that instruction only, is "
    "recorded with its position counting from 1, and the loop carries on. The instructions may be a "
    "generator, so number them with `enumerate(instructions, start=1)` and do not ask for their length.",
)
def settles_batch(s):
    path = new_ledger("check_settle.db")
    batch = [
        ("okafor_cash", "okafor_settlement", 40_000_000),
        ("lindqvist_cash", "lindqvist_settlement", 90_000_000),
        ("lindqvist_cash", "lindqvist_settlement", 30_000_000),
        ("okafor_cash", "okafor_setlement", 5_000_000),
        ("okafor_settlement", "okafor_cash", 10_000_000),
    ]
    what = 'settle("check_settle.db", five_instructions)'
    failures = call(s, what, "settle", path, (instruction for instruction in batch))
    expect.is_type(failures, list, what=what)
    expect.equal(
        [tuple(item) if isinstance(item, (list, tuple)) else item for item in failures],
        [(2, "insufficient funds"), (4, "unknown account")],
        what=what,
    )
    expect_balances(
        path,
        {
            "okafor_cash": 220_000_000,
            "okafor_settlement": 30_000_000,
            "lindqvist_cash": 50_000_000,
            "lindqvist_settlement": 31_250_000,
        },
        "After the batch",
    )
    expect.equal(call(s, 'settle("check_settle.db", [])', "settle", path, []), [], what='settle("check_settle.db", [])')


@check(
    "settle closes the ledger however it finishes, and does not hide an unexpected error",
    category="edge",
    concept="py.context_managers",
    feedback="An unknown account and insufficient funds are business outcomes: record them. Any other "
    "exception is a defect, and `settle` should let it out, with the earlier transfers committed, the "
    "failing one rolled back, and the connection closed on the way. `with open_ledger(path) as conn:` "
    "around the loop does the closing on every way out.",
)
def settle_always_closes(s):
    path = new_ledger("check_closing.db")
    what = 'settle("check_closing.db", instructions)'
    with Watch() as watch:
        call(s, what, "settle", path, [("okafor_cash", "okafor_settlement", 1_000_000)])
    expect.true(
        bool(watch.opened),
        f"`{what}` did not open the ledger through `ledger.connect`.",
    )
    expect.true(
        all(is_closed(conn) for conn in watch.opened),
        f"`{what}` returned, and a connection it opened is still open.",
    )

    faulty = [
        ("okafor_cash", "okafor_settlement", 2_000_000),
        ("lindqvist_cash", "lindqvist_settlement", "30,000,000"),
        ("okafor_cash", "okafor_settlement", 4_000_000),
    ]
    with Watch() as watch:
        try:
            result = s.fn("settle")(path, faulty)
        except TypeError:
            result = None
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(
                f"An instruction whose amount was text made the ledger raise TypeError, but what came out of "
                f"`settle` was {type(exc).__name__}: {exc}"
            ) from None
        else:
            raise CheckFailed(
                f"An instruction whose amount was text made the ledger raise TypeError, and `settle` returned "
                f"{result!r} as if nothing unexpected had happened. Catch only the errors you were asked to record."
            )
    expect.true(
        all(is_closed(conn) for conn in watch.opened),
        "`settle` let the unexpected error out, but left its connection open.",
    )
    expect_balances(
        path,
        {
            "okafor_cash": 247_000_000,
            "okafor_settlement": 3_000_000,
            "lindqvist_cash": 80_000_000,
            "lindqvist_settlement": 1_250_000,
        },
        "After a batch that was stopped at its second instruction by an unexpected error",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.context_managers",
    feedback="A hidden case makes a posting on a connection from `open_ledger` without any transaction, "
    "leaves the block, and looks at what was committed; it then uses the same ledger file again. Closing "
    "a connection must not commit unfinished work, and nothing may be left locked or half-done for the "
    "next user of the file. `open_ledger` guards the connection; only `transactional` decides what is "
    "committed.",
)
def closing_does_not_commit(s):
    path = new_ledger("check_uncommitted.db")
    with manager(s, "open_ledger(...)", path) as conn:
        ledger.post(conn, "okafor_cash", -75_000_000)
    expect_balances(path, ACCOUNTS, "afterwards")
    try:
        with manager(s, "open_ledger(...)", path) as conn:
            ledger.post(conn, "okafor_cash", -75_000_000)
            raise Crash("stop")
    except Crash:
        pass
    expect_balances(path, ACCOUNTS, "afterwards")
    with manager(s, "open_ledger(...)", path) as conn:
        call(s, "transfer(...)", "transfer", conn, "okafor_cash", "okafor_settlement", 1_000)
        ledger.post(conn, "okafor_cash", -5)
    expect_balances(path, {"okafor_cash": 249_999_000, "okafor_settlement": 1_000}, "afterwards")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.iterators",
    feedback="A hidden case settles batches in which the first instruction fails, in which every "
    "instruction fails, in which a transfer empties an account exactly, and in which a success follows "
    "a failure on the same accounts. A failure must leave no trace on later instructions: positions keep "
    "counting, balances are as the successful transfers alone would leave them, and an account taken "
    "to exactly zero is not overdrawn.",
)
def awkward_batches(s):
    settle = s.fn("settle")
    path = new_ledger("check_awkward.db")
    failures = settle(
        path,
        iter(
            [
                ("nobody", "okafor_cash", 1),
                ("lindqvist_settlement", "lindqvist_cash", 1_250_000),
                ("lindqvist_settlement", "lindqvist_cash", 1),
                ("lindqvist_cash", "lindqvist_settlement", 81_250_000),
                ("okafor_cash", "nobody", 250_000_000),
                ("okafor_cash", "okafor_settlement", 250_000_000),
            ]
        ),
    )
    expect.equal(
        [tuple(item) for item in failures],
        [(1, "unknown account"), (3, "insufficient funds"), (5, "unknown account")],
        what="the failures",
    )
    expect_balances(
        path,
        {"okafor_cash": 0, "okafor_settlement": 250_000_000, "lindqvist_cash": 0, "lindqvist_settlement": 81_250_000},
        "afterwards",
    )
    failures = settle(path, [("okafor_cash", "okafor_settlement", 1), ("x", "y", 1)])
    expect.equal([tuple(item) for item in failures], [(1, "insufficient funds"), (2, "unknown account")], what="the failures")
    expect_balances(path, {"okafor_cash": 0, "okafor_settlement": 250_000_000}, "afterwards")
