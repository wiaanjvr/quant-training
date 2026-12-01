import contextlib
import itertools
import shutil
import sqlite3

from qcheck import CheckFailed, check, expect

ACCOUNT, TICKER, TRADE = "ACC0021", "KGN", "TRD-0412"
QUANTITY, PRICE = 9240, 216.51
AMOUNT = 2_000_552.40  # 9,240 x 216.51, worked by hand
BALANCE_BEFORE = 10_311_864.69  # the sum of ACC0021's cash movements in transactions.csv
SHARES_BEFORE = 344_200  # holdings.csv

OPEN = (
    "Your script ends with a transaction still open: a BEGIN that was never followed by COMMIT. Nothing "
    "since that BEGIN has been committed, so every other connection still sees this morning's book, and "
    "the work will be rolled back when the connection closes."
)

# Copies of the database on which one of the three writes fails, as the loader's did at 06:52.
POSITION_FAILS = """
CREATE TRIGGER crash_on_position_update BEFORE UPDATE ON positions
BEGIN SELECT RAISE(ABORT, 'disk I/O error while writing positions'); END;
CREATE TRIGGER crash_on_position_insert BEFORE INSERT ON positions
BEGIN SELECT RAISE(ABORT, 'disk I/O error while writing positions'); END;
"""
LOG_FAILS = """
CREATE TRIGGER crash_on_log_insert BEFORE INSERT ON trade_log
BEGIN SELECT RAISE(ABORT, 'disk I/O error while writing trade_log'); END;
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


def book(rows_of):
    """ACC0021's balance, its KGN position and its TRD-0412 log rows, from a query function."""
    balance = rows_of(f"SELECT balance FROM cash_balances WHERE account_id = '{ACCOUNT}'")
    shares = rows_of(f"SELECT quantity FROM positions WHERE account_id = '{ACCOUNT}' AND ticker = '{TICKER}'")
    logged = rows_of(f"SELECT COUNT(*) FROM trade_log WHERE trade_id = '{TRADE}'")
    return (balance[0][0] if balance else None, shares[0][0] if shares else None, logged[0][0])


def replay(s, sabotage):
    """Run the player's statements on a fresh copy where one write fails.

    Stops at the first failing statement, as the workstation does, then closes the connection, which
    rolls back anything left uncommitted. Returns the state a new connection then finds, and where the
    script stopped."""
    path = f"replay_{next(_copies)}.db"
    shutil.copyfile(s.reference_path, path)
    with contextlib.closing(sqlite3.connect(path)) as prepare:
        prepare.executescript(sabotage)
    stopped = None
    connection = sqlite3.connect(path, isolation_level=None, timeout=0.5)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        for text in s.statements:
            try:
                connection.execute(text).fetchall()
            except sqlite3.Error as error:
                stopped = (text.splitlines()[0][:80], str(error))
                break
    finally:
        connection.close()
    with contextlib.closing(sqlite3.connect(path)) as reader:
        state = book(lambda sql: reader.execute(sql).fetchall())
    return state, stopped


def expect_nothing_committed(s, sabotage, table):
    (balance, shares, logged), stopped = replay(s, sabotage)
    where = f"Your script stopped at `{stopped[0]}` ({stopped[1]})." if stopped else "Your script ran to the end."
    leftovers = []
    if balance is None or abs(balance - BALANCE_BEFORE) > 0.005:
        leftovers.append(f"ACC0021's balance is {balance:,.2f} (it was {BALANCE_BEFORE:,.2f})" if balance is not None else "ACC0021 has no cash row")
    if shares != SHARES_BEFORE:
        leftovers.append(f"its KGN position is {shares} (it was {SHARES_BEFORE:,})")
    if logged:
        leftovers.append("TRD-0412 is in the trade log")
    expect.true(
        not leftovers,
        f"I replayed your script on a copy of the database where every write to `{table}` fails, as the "
        f"loader's did at 06:52. {where} When I then opened the database again, this had been committed: "
        f"{'; '.join(leftovers)}. Half a trade is in the book.",
    )


@check(
    "ACC0021's committed cash falls by 2,000,552.40",
    concept="sql.acid",
    feedback="The amount is quantity times price: 9,240 x 216.51 = 2,000,552.40, subtracted from ACC0021's "
    "balance only. Check the WHERE clause of your UPDATE, and that the change was committed.",
)
def cash_debited(s):
    rows = committed(s, f"SELECT balance FROM cash_balances WHERE account_id = '{ACCOUNT}'")
    expect.close(rows[0][0], 8_311_312.29, tol=0.005, what="ACC0021's committed balance")


@check(
    "ACC0021's committed KGN position rises by 9,240 shares",
    concept="sql.acid",
    feedback="The trust already holds 344,200 KGN, so its row is updated, not inserted: 344,200 + 9,240 = "
    "353,440, committed together with the cash.",
)
def position_credited(s):
    rows = committed(s, f"SELECT quantity FROM positions WHERE account_id = '{ACCOUNT}' AND ticker = '{TICKER}'")
    expect.equal(rows[0][0] if rows else None, SHARES_BEFORE + QUANTITY, what="ACC0021's committed KGN position")


@check(
    "trade_log holds exactly one committed row for TRD-0412, amount negative",
    concept="sql.acid",
    feedback="One committed row, all eight columns: the trade id, account, ticker, side BUY, 9,240, 216.51, the amount "
    "-2,000,552.40 (cash leaving the account is negative, as in `transactions`) and the date 2026-10-30.",
)
def logged_once(s):
    rows = committed(
        s,
        "SELECT trade_id, account_id, ticker, side, quantity, price, amount, trade_date FROM trade_log",
    )
    expect.equal(len(rows), 1, what="the number of committed rows in trade_log")
    trade_id, account, ticker, side, quantity, price, amount, trade_date = rows[0]
    expect.equal((trade_id, account, ticker, side, quantity, trade_date),
                 (TRADE, ACCOUNT, TICKER, "BUY", QUANTITY, "2026-10-30"), what="the trade_log row")
    expect.close(price, PRICE, tol=1e-9, what="the trade_log price")
    expect.close(amount, -AMOUNT, tol=0.005, what="the trade_log amount")


@check(
    "No transaction is left open when the script ends",
    concept="sql.acid",
    feedback="Every BEGIN needs a COMMIT once all three writes have succeeded.",
)
def nothing_open(s):
    expect.true(not s.in_transaction, OPEN)


@check(
    "No other account's cash or positions change",
    category="edge",
    concept="sql.constraints",
    feedback="Each UPDATE needs a WHERE clause that picks out exactly one row: the cash by account, the "
    "position by account and ticker together. Without it, every account pays for the Nkosi trust's shares.",
)
def others_untouched(s):
    for table, key in [("cash_balances", "account_id"), ("positions", "account_id, ticker")]:
        query = f"SELECT * FROM {table} WHERE NOT (account_id = '{ACCOUNT}'" + (
            f" AND ticker = '{TICKER}')" if table == "positions" else ")"
        ) + f" ORDER BY {key}"
        before = s.query(query, fresh=True).rows
        after = committed(s, query)
        changed = [row for row in after if row not in before] or [row for row in before if row not in after]
        expect.true(
            not changed,
            f"Rows of `{table}` other than the Nkosi trust's {'KGN position' if table == 'positions' else 'cash'} "
            f"changed; for example {changed[0] if changed else ''}. Only ACC0021 bought anything.",
        )


@check(
    "The script ends with one row: account_id, balance, quantity",
    concept="sql.acid",
    feedback="The last statement is a SELECT joining `cash_balances` to `positions` on the account, for "
    "ACC0021 and KGN, with exactly the columns account_id, balance and quantity.",
)
def final_row(s):
    s.expect_result(rows=[("ACC0021", 8_311_312.29, 353_440)], columns=["account_id", "balance", "quantity"])


@check(
    "If the position cannot be written, the cash is not debited and nothing is logged",
    concept="sql.acid",
    feedback="Outside BEGIN ... COMMIT each statement commits as soon as it finishes, so a failure part way "
    "through leaves the earlier writes in the book. Put all three writes in one transaction.",
)
def atomic_when_position_fails(s):
    expect_nothing_committed(s, POSITION_FAILS, "positions")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.acid",
    feedback="A hidden replay makes a different one of the three writes fail. Whichever write fails, and "
    "whatever order you wrote them in, none of the others may be committed: every write of the trade "
    "belongs inside the same transaction, and COMMIT comes after the last of them.",
)
def atomic_when_log_fails(s):
    expect_nothing_committed(s, LOG_FAILS, "trade_log")
