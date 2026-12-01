import contextlib
import copy
import itertools
import sqlite3

from qcheck import CheckFailed, check, expect, short


def trade(trade_id, account, ticker, side, quantity, price):
    return {"trade_id": trade_id, "account_id": account, "ticker": ticker, "side": side,
            "quantity": quantity, "price": price, "trade_date": "2026-10-30"}


# Prices are the closes of 2026-10-30. Balances before: ACC0035 2,187,993.13, ACC0057 7,365,260.07,
# ACC0053 1,280,113.77, ACC0055 1,623,375.86 (sums of transactions.csv); positions from holdings.csv.
BUY = trade("TRD-0421", "ACC0035", "DNP", "BUY", 2000, 134.35)        # 268,700.00 out; DNP 24,400 -> 26,400
SELL = trade("TRD-0422", "ACC0057", "AMM", "SELL", 5000, 197.92)      # 989,600.00 in; AMM 132,300 -> 127,300
NEW = trade("TRD-0423", "ACC0035", "BKL", "BUY", 3000, 82.56)         # 247,680.00 out; BKL not held before
DOLLARS = trade("TRD-0429", "ACC0053", "IRA", "BUY", 1000, 92.33)     # 92,330.00 out; IRA 20,900 -> 21,900
OVERDRAFT = trade("TRD-0424", "ACC0055", "MSG", "BUY", 10000, 342.41)  # 3,424,100.00 > 1,623,375.86
OVERSELL = trade("TRD-0425", "ACC0048", "KGN", "SELL", 20000, 216.51)  # holds 14,190
UNKNOWN = trade("TRD-0426", "ACC0035", "KGNX", "BUY", 100, 216.51)     # no such security
NO_CASH = trade("TRD-0427", "ACC0073", "KGN", "BUY", 100, 216.51)      # account opened today, no cash row
NOT_HELD = trade("TRD-0428", "ACC0048", "AMM", "SELL", 500, 197.92)    # ACC0048 holds no AMM

_ledgers = itertools.count(1)


def ledger():
    """A fresh copy of the ledger for one check."""
    from ledger_tools import fresh_ledger

    return fresh_ledger(f"check_ledger_{next(_ledgers)}.db")


def read(path, sql, params=()):
    with contextlib.closing(sqlite3.connect(path, timeout=0.2)) as connection:
        return connection.execute(sql, params).fetchall()


def balance(path, account):
    rows = read(path, "SELECT balance FROM cash_balances WHERE account_id = ?", (account,))
    return rows[0][0] if rows else None


def shares(path, account, ticker):
    rows = read(path, "SELECT quantity FROM positions WHERE account_id = ? AND ticker = ?", (account, ticker))
    return rows[0][0] if rows else None


def snapshot(path):
    """Everything the loader may write, as plain sorted rows."""
    return {
        table: read(path, f"SELECT * FROM {table} ORDER BY 1, 2")
        for table in ("cash_balances", "positions", "trade_log")
    }


def run(s, path, trades):
    """Call the loader and check the shape of what it returns."""
    what = f"load_trades(path, [{', '.join(t['trade_id'] for t in trades)}])"
    result = s.call("load_trades", path, trades)
    expect.is_type(result, dict, what=what)
    for key in ("booked", "skipped", "rejected"):
        expect.true(key in result, f'`{what}` should return a dict with the key "{key}"; its keys are {short(sorted(result))}.')
    for item in result["rejected"]:
        expect.true(
            isinstance(item, (tuple, list)) and len(item) == 2 and isinstance(item[1], str) and item[1].strip(),
            f"Each entry of `rejected` should be a `(trade_id, reason)` pair with the reason as text, but one is {short(item)}.",
        )
    return result, what


def expect_rejected(s, bad, what_kind):
    """The trade is rejected, leaves no trace, and a good trade after it (TRD-0421) is still booked."""
    path = ledger()
    before = snapshot(path)
    result, what = run(s, path, [bad, BUY])
    expect.equal([item[0] for item in result["rejected"]], [bad["trade_id"]], what=f"the trade ids in {what}['rejected']")
    expect.equal(result["booked"], [BUY["trade_id"]], what=f"{what}['booked']")
    after = snapshot(path)
    # What the ledger should hold: the morning's rows, plus TRD-0421 and nothing else.
    cash_expected = {row[0]: row[2] for row in before["cash_balances"]}
    cash_expected["ACC0035"] -= 268_700.00
    positions_expected = {(row[0], row[1]): row[2] for row in before["positions"]}
    positions_expected[("ACC0035", "DNP")] += 2000
    cash_found = {row[0]: row[2] for row in after["cash_balances"]}
    positions_found = {(row[0], row[1]): row[2] for row in after["positions"]}
    leftovers = []
    for account in sorted(set(cash_expected) | set(cash_found)):
        want, got = cash_expected.get(account), cash_found.get(account)
        if want is None or got is None or abs(want - got) > 0.005:
            leftovers.append(f"{account}'s cash is {short(got)} where it should be {short(want and round(want, 2))}")
    for key in sorted(set(positions_expected) | set(positions_found)):
        if positions_expected.get(key) != positions_found.get(key):
            leftovers.append(f"{key[0]}'s {key[1]} position is {short(positions_found.get(key))} where it should be "
                             f"{short(positions_expected.get(key))}")
    logged = [row[0] for row in after["trade_log"]]
    if logged != [BUY["trade_id"]]:
        leftovers.append(f"trade_log holds {short(logged)} where it should hold only TRD-0421")
    expect.true(
        not leftovers,
        f"{bad['trade_id']} ({what_kind}) was rejected, but it left something behind: {'; '.join(leftovers[:3])}. "
        "A rejected trade must leave every table exactly as it was.",
    )


@check(
    "A purchase moves the cash, the position and the trade log together",
    concept="sql.acid",
    feedback="A purchase takes quantity x price out of the account's cash and adds the shares to its "
    "position; the trade log row carries the amount as a negative number, rounded to the cent.",
)
def books_a_purchase(s):
    path = ledger()
    result, what = run(s, path, [BUY])
    expect.equal(result["booked"], ["TRD-0421"], what=f"{what}['booked']")
    expect.close(balance(path, "ACC0035"), 2_187_993.13 - 268_700.00, tol=0.005, what="ACC0035's committed balance")
    expect.equal(shares(path, "ACC0035", "DNP"), 26_400, what="ACC0035's committed DNP position")
    rows = read(path, "SELECT trade_id, account_id, ticker, side, quantity, price, amount, trade_date FROM trade_log")
    expect.equal(len(rows), 1, what="the number of rows in trade_log")
    expect.equal(rows[0][:5] + (rows[0][7],), ("TRD-0421", "ACC0035", "DNP", "BUY", 2000, "2026-10-30"), what="the trade_log row")
    expect.close(rows[0][6], -268_700.00, tol=0.005, what="the trade_log amount for TRD-0421")


@check(
    "A sale adds cash and reduces the position",
    concept="sql.acid",
    feedback="A sale is the mirror image: the amount is positive, and the position falls by the quantity. "
    "It cannot fall through the upsert: SQLite tests `quantity >= 0` on the negative row it would insert "
    "before it finds the existing position, so the sale is refused. Reduce the position with an UPDATE.",
)
def books_a_sale(s):
    path = ledger()
    result, what = run(s, path, [SELL])
    expect.equal(result["booked"], ["TRD-0422"], what=f"{what}['booked']")
    expect.close(balance(path, "ACC0057"), 7_365_260.07 + 989_600.00, tol=0.005, what="ACC0057's committed balance")
    expect.equal(shares(path, "ACC0057", "AMM"), 127_300, what="ACC0057's committed AMM position")
    amount = read(path, "SELECT amount FROM trade_log WHERE trade_id = 'TRD-0422'")
    expect.close(amount[0][0] if amount else None, 989_600.00, tol=0.005, what="the trade_log amount for TRD-0422")


@check(
    "A purchase of a security the account does not hold creates the position",
    category="edge",
    concept="sql.upserts",
    feedback="ACC0035 holds no BKL, so an UPDATE of its BKL position matches no row and does nothing. An "
    "upsert inserts the row when it is missing and updates it when it is there.",
)
def opens_a_position(s):
    path = ledger()
    result, what = run(s, path, [NEW])
    expect.equal(result["booked"], ["TRD-0423"], what=f"{what}['booked']")
    expect.equal(shares(path, "ACC0035", "BKL"), 3000, what="ACC0035's committed BKL position")


@check(
    "Running the same trades a second time books nothing and changes nothing",
    concept="sql.upserts",
    feedback="A rerun must see that each trade is already in `trade_log` and skip all of it, including the "
    "cash and the position. Adding to the position again is exactly the double booking Dev feared.",
)
def rerun_is_harmless(s):
    path = ledger()
    morning = [BUY, SELL, NEW, DOLLARS]
    first, what = run(s, path, morning)
    expect.equal(first["booked"], [t["trade_id"] for t in morning], what=f"{what}['booked'] on the first run")
    once = snapshot(path)
    second, _ = run(s, path, morning)
    expect.equal(second["booked"], [], what=f"{what}['booked'] on the second run")
    expect.equal(second["skipped"], [t["trade_id"] for t in morning], what=f"{what}['skipped'] on the second run")
    expect.equal(second["rejected"], [], what=f"{what}['rejected'] on the second run")
    expect.true(snapshot(path) == once, "The second run changed the ledger. After a rerun, the cash, the "
                "positions and the trade log must be exactly as the first run left them.")


@check(
    "A purchase the cash cannot cover is rejected and leaves no trace; the next trade is booked",
    concept="sql.acid",
    feedback="When a write fails, the trade's earlier writes are still pending on the connection. Unless the "
    "except clause rolls them back, the next COMMIT commits them with the next trade, or the next BEGIN "
    "fails because a transaction is already open.",
)
def overdraft_leaves_no_trace(s):
    expect_rejected(s, OVERDRAFT, "a purchase of 3,424,100.00 against a balance of 1,623,375.86")


@check(
    "A sale of more shares than the account holds is rejected and leaves no trace",
    concept="sql.constraints",
    feedback="`positions` refuses a quantity below zero. Let that refusal undo the whole trade, including "
    "the cash that would have arrived for shares the client never had.",
)
def oversell_leaves_no_trace(s):
    expect_rejected(s, OVERSELL, "a sale of 20,000 KGN from a position of 14,190")


@check(
    "A trade in a security that does not exist is rejected and leaves no trace",
    category="edge",
    concept="sql.constraints",
    feedback="SQLite enforces foreign keys only on a connection that has run `PRAGMA foreign_keys = ON`, and "
    "the pragma does nothing inside a transaction. Run it once, straight after connecting.",
)
def unknown_security_leaves_no_trace(s):
    expect_rejected(s, UNKNOWN, "a purchase of KGNX, which is not in `securities`")


@check(
    "A trade for an account with no cash row is rejected and leaves no trace",
    category="edge",
    concept="se.assertions",
    feedback="An UPDATE whose WHERE matches no row is not an error: it changes nothing and the trade carries "
    "on, so the client receives shares without paying. `cursor.rowcount` says how many rows a statement "
    "changed. Check it is exactly 1, and raise if not, so that the trade is rolled back.",
)
def account_without_cash_leaves_no_trace(s):
    expect_rejected(s, NO_CASH, "a purchase for ACC0073, which has no row in `cash_balances`")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="se.assertions",
    feedback="A hidden case sells a security the account does not hold at all. If your loader reduces the "
    "position with an UPDATE, that UPDATE matches no row, raises nothing, and the account is paid for "
    "shares it never had. Either check the row count of every write or let a constraint refuse it.",
)
def sale_of_unheld_security(s):
    path = ledger()
    before = snapshot(path)
    result, _ = run(s, path, [NOT_HELD])
    expect.true([item[0] for item in result["rejected"]] == ["TRD-0428"] and snapshot(path) == before,
                "the sale should be rejected and leave the ledger unchanged")


@check(
    "After a morning with a rejected trade, the database is closed and unlocked",
    concept="sql.acid",
    feedback="Close the connection in a `finally` clause and roll back in the `except`, so that neither an "
    "error nor a return can leave a transaction holding the database.",
)
def leaves_database_unlocked(s):
    path = ledger()
    run(s, path, [OVERDRAFT, BUY])
    connection = sqlite3.connect(path, timeout=0.2, isolation_level=None)
    try:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("ROLLBACK")
    except sqlite3.OperationalError as error:
        raise CheckFailed(
            f"After `load_trades` returned, another connection could not start writing ({error}). The loader "
            "left a transaction open or a connection holding a lock: the advisers' screen would wait on it."
        ) from None
    finally:
        connection.close()
