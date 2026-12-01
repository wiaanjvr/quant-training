"""The firm's cash ledger: account balances held in a SQLite database, in whole cents."""

import sqlite3


def connect(path):
    """Open the ledger at `path`, creating the accounts table if the file is new, and return the connection.

    A connection that finds the ledger locked by another writer waits half a second and then raises
    sqlite3.OperationalError.
    """
    conn = sqlite3.connect(path, timeout=0.5)
    conn.execute("CREATE TABLE IF NOT EXISTS accounts (name TEXT PRIMARY KEY, balance_cents INTEGER NOT NULL)")
    return conn


def open_account(conn, name, balance_cents=0):
    """Add an account with an opening balance in cents. Not committed until the caller commits."""
    conn.execute("INSERT INTO accounts (name, balance_cents) VALUES (?, ?)", (name, balance_cents))


def balance(conn, name):
    """Return the balance of an account in cents. Raises KeyError if there is no such account."""
    row = conn.execute("SELECT balance_cents FROM accounts WHERE name = ?", (name,)).fetchone()
    if row is None:
        raise KeyError(name)
    return row[0]


def post(conn, name, amount_cents):
    """Add `amount_cents` to an account; a negative amount takes money out. Not committed until the caller commits.

    Raises KeyError if there is no such account, and ValueError if the posting would overdraw it.
    """
    new_balance = balance(conn, name) + amount_cents
    if new_balance < 0:
        raise ValueError(f"{name} would be overdrawn by {-new_balance} cents")
    conn.execute("UPDATE accounts SET balance_cents = ? WHERE name = ?", (new_balance, name))
