import contextlib
import itertools
import shutil
import sqlite3

from qcheck import CheckFailed, check, expect

BEFORE = {"ACC0020": 903_456.12, "ACC0060": 462_490.52}  # sums of transactions.csv
OPEN = ("Your script ends with a transaction still open: nothing since BEGIN has been committed, so every "
        "other connection still sees the money where it was.")
CREDIT_FAILS = """
CREATE TRIGGER crash_on_credit BEFORE UPDATE ON cash_balances WHEN NEW.account_id = 'ACC0060'
BEGIN SELECT RAISE(ABORT, 'disk I/O error while writing cash_balances'); END;
"""
RECORD_FAILS = """
CREATE TRIGGER crash_on_record BEFORE INSERT ON cash_transfers
BEGIN SELECT RAISE(ABORT, 'disk I/O error while writing cash_transfers'); END;
"""
DEBIT_FAILS = """
CREATE TRIGGER crash_on_debit BEFORE UPDATE ON cash_balances WHEN NEW.account_id = 'ACC0020'
BEGIN SELECT RAISE(ABORT, 'disk I/O error while writing cash_balances'); END;
"""
_copies = itertools.count(1)


def committed(s, sql):
    """Rows as a second connection sees them: only what the player's script committed."""
    if not s.in_transaction:
        return s.query(sql, committed=True).rows
    # A transaction left open may hold a lock: read with a short wait rather than the default five seconds.
    try:
        with contextlib.closing(sqlite3.connect(s.database_path, timeout=0.2)) as reader:
            return reader.execute(sql).fetchall()
    except sqlite3.OperationalError:
        raise CheckFailed(OPEN) from None


def replay_leaves_nothing(s, sabotage, what):
    path = f"replay_{next(_copies)}.db"
    shutil.copyfile(s.reference_path, path)
    with contextlib.closing(sqlite3.connect(path)) as prepare:
        prepare.executescript(sabotage)
    connection = sqlite3.connect(path, isolation_level=None, timeout=0.5)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        for text in s.statements:
            try:
                connection.execute(text).fetchall()
            except sqlite3.Error:
                break
    finally:
        connection.close()
    with contextlib.closing(sqlite3.connect(path)) as reader:
        balances = dict(reader.execute("SELECT account_id, balance FROM cash_balances WHERE account_id IN ('ACC0020', 'ACC0060')"))
        records = reader.execute("SELECT COUNT(*) FROM cash_transfers").fetchone()[0]
    moved = {a: b for a, b in balances.items() if abs(b - BEFORE[a]) > 0.005}
    expect.true(
        not moved and records == 0,
        f"I replayed your script on a copy where {what} fails. Afterwards the database held: "
        + (", ".join(f"{a} at {b:,.2f} (was {BEFORE[a]:,.2f})" for a, b in sorted(moved.items())) or "balances unchanged")
        + (f", and {records} transfer record(s)" if records else "")
        + ". Part of the transfer was committed without the rest.",
    )


@check("ACC0020 is debited and ACC0060 credited with 250,000.00, committed", concept="sql.acid",
       feedback="Subtract from ACC0020 and add to ACC0060, each UPDATE limited to its own account, and commit.")
def balances_moved(s):
    rows = dict(committed(s, "SELECT account_id, balance FROM cash_balances WHERE account_id IN ('ACC0020', 'ACC0060')"))
    expect.close(rows.get("ACC0020"), BEFORE["ACC0020"] - 250_000, tol=0.005, what="ACC0020's committed balance")
    expect.close(rows.get("ACC0060"), BEFORE["ACC0060"] + 250_000, tol=0.005, what="ACC0060's committed balance")


@check("One committed transfer record for TRF-0091", concept="sql.acid",
       feedback="One row: TRF-0091, from ACC0020, to ACC0060, 250000.00, dated 2026-11-02.")
def recorded(s):
    rows = committed(s, "SELECT transfer_id, from_account, to_account, amount, transfer_date FROM cash_transfers")
    expect.equal(rows, [("TRF-0091", "ACC0020", "ACC0060", 250000.0, "2026-11-02")], what="the committed cash_transfers rows")


@check("No transaction is left open", concept="sql.acid", feedback="COMMIT after the last of the three writes.")
def nothing_open(s):
    expect.true(not s.in_transaction, OPEN)


@check("No other account's cash changes", category="edge", concept="sql.acid",
       feedback="Each UPDATE needs a WHERE naming its one account.")
def others_untouched(s):
    query = "SELECT account_id, balance FROM cash_balances WHERE account_id NOT IN ('ACC0020', 'ACC0060') ORDER BY account_id"
    expect.true(committed(s, query) == s.query(query, fresh=True).rows, "Accounts other than ACC0020 and ACC0060 changed.")


@check("If the credit fails, the debit is not committed", concept="sql.acid",
       feedback="Outside a transaction each statement commits as soon as it finishes. Put the debit, the "
       "credit and the record between BEGIN and COMMIT.")
def credit_fails(s):
    replay_leaves_nothing(s, CREDIT_FAILS, "crediting ACC0060")


@check("Hidden check", hidden=True, category="edge", concept="sql.acid",
       feedback="Whichever of the three writes fails, the other two must not be committed: all three belong "
       "inside one transaction, with COMMIT after the last.")
def other_writes_fail(s):
    replay_leaves_nothing(s, RECORD_FAILS, "recording the transfer")
    replay_leaves_nothing(s, DEBIT_FAILS, "debiting ACC0020")


@check("The script ends with the two balances", concept="sql.acid",
       feedback="SELECT account_id, balance for ACC0020 and ACC0060, ordered by account_id, after COMMIT.")
def final_balances(s):
    s.expect_result(rows=[("ACC0020", 653_456.12), ("ACC0060", 712_490.52)], columns=["account_id", "balance"], ordered=True)
