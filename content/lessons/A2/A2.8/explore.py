# Explore: change things, run, look at the output and the Variables panel.
# Nothing here is graded.
import sqlite3
from contextlib import contextmanager

# 1. A context manager that records what happens to it.
events = []


class Tracked:
    """Record when a block is entered and how it is left."""

    def __init__(self, name):
        self.name = name

    def __enter__(self):
        events.append(f"enter {self.name}")
        return self

    def __exit__(self, exc_type, exc, tb):
        outcome = "clean" if exc_type is None else exc_type.__name__
        events.append(f"exit {self.name} ({outcome})")
        return False          # False or None: an exception carries on to the caller


with Tracked("valuation"):
    events.append("working")

print(events)


# 2. The same idea written as a generator. It has a fault that only a crash reveals.
locks = set()                 # the names of the files that are locked at this moment


@contextmanager
def locked(name):
    locks.add(name)
    yield name
    locks.discard(name)


with locked("holdings.csv"):
    print("inside the block:", locks)
print("after the block: ", locks)


# 3. A two-account ledger in an in-memory database. Balances are in cents.
conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE accounts (name TEXT PRIMARY KEY, balance_cents INTEGER)")
with conn:                    # a sqlite3 connection used with `with` is one transaction
    conn.execute("INSERT INTO accounts VALUES ('okafor_cash', 250000000)")
    conn.execute("INSERT INTO accounts VALUES ('okafor_settlement', 0)")

# The two halves of moving 500,000.00 from the cash account to the settlement account.
DEBIT = "UPDATE accounts SET balance_cents = balance_cents - 50000000 WHERE name = 'okafor_cash'"
CREDIT = "UPDATE accounts SET balance_cents = balance_cents + 50000000 WHERE name = 'okafor_settlement'"


def balances():
    """Return every balance in the ledger as a dict of account name -> cents."""
    return dict(conn.execute("SELECT name, balance_cents FROM accounts"))


print(balances())
