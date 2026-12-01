import functools
from contextlib import contextmanager

from vh import ledger


@contextmanager
def open_ledger(path):
    """Context manager: yield a connection to the ledger at `path` and close it on every way out.

    Closing does not commit. Only completed transactions survive.
    """
    conn = ledger.connect(path)
    try:
        yield conn
    finally:
        conn.close()


def transactional(function):
    """Decorator: run a function whose first argument is a connection inside one transaction on it.

    If the function returns, its postings are committed and its return value is passed on.
    If it raises, its postings are rolled back and the exception continues to the caller.
    """

    @functools.wraps(function)
    def wrapper(conn, *args, **kwargs):
        with conn:                      # commit if the block completes, roll back if it raises
            return function(conn, *args, **kwargs)

    return wrapper


@transactional
def transfer(conn, source, target, amount_cents):
    """Move `amount_cents` (whole cents) from `source` to `target`: both postings, or neither."""
    ledger.post(conn, source, -amount_cents)
    ledger.post(conn, target, amount_cents)


def settle(path, instructions):
    """Attempt each (source, target, amount_cents) instruction as its own transaction.

    Returns a list of (position from 1, reason) for the instructions that failed.
    """
    failures = []
    with open_ledger(path) as conn:
        for position, (source, target, amount_cents) in enumerate(instructions, start=1):
            try:
                transfer(conn, source, target, amount_cents)
            except KeyError:
                failures.append((position, "unknown account"))
            except ValueError:
                failures.append((position, "insufficient funds"))
    return failures
