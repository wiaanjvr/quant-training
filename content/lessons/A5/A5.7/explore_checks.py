import sqlite3

from qcheck import check, expect

BEFORE = 7_365_260.07
AFTER_DEBIT = BEFORE - 1_021_100.00


def committed_balance(s):
    """ACC0057's balance as a second connection sees it: only what has been committed. None if locked."""
    try:
        connection = sqlite3.connect(s.database_path, timeout=0.2)
        try:
            row = connection.execute("SELECT balance FROM cash_balances WHERE account_id = 'ACC0057'").fetchone()
        finally:
            connection.close()
    except sqlite3.Error:
        return None
    return row[0] if row else None


def close_to(value, target):
    return value is not None and abs(value - target) < 0.005


def failed_on_foreign_key(s):
    return s.error is not None and "foreign key" in s.error.get("message", "").lower()


@check("The third statement failed and the first two had already committed")
def e1(s):
    expect.true(failed_on_foreign_key(s), "the script should stop on a FOREIGN KEY failure")
    expect.true(not s.in_transaction, "no transaction should be open")
    expect.true(close_to(committed_balance(s), AFTER_DEBIT), "the debit should be committed")


@check("Inside BEGIN, the failure left nothing committed")
def e2(s):
    expect.true(failed_on_foreign_key(s), "the script should stop on a FOREIGN KEY failure")
    expect.true(s.in_transaction, "the transaction should still be open")
    expect.true(close_to(committed_balance(s), BEFORE), "the committed balance should be unchanged")


@check("A ROLLBACK by choice undid a successful trade")
def e3(s):
    expect.true(s.error is None, "the script should run without an error")
    expect.true(s.sql_uses("rollback"), "the script should use ROLLBACK")
    expect.true(not s.in_transaction, "no transaction should be open")
    expect.true(close_to(committed_balance(s), BEFORE), "the committed balance should be unchanged")
    logged = s.query("SELECT COUNT(*) FROM trade_log WHERE trade_id = 'TRD-0415'").rows[0][0]
    expect.true(logged == 0, "the trade log should be empty again")


@check("The trade log insert runs twice and books once")
def e4(s):
    expect.true(s.error is None, "the script should run without an error")
    inserts = [st for st in s.statements if "insert into trade_log" in " ".join(st.lower().split())]
    expect.true(len(inserts) >= 2, "the trade_log INSERT should appear at least twice")
    expect.true(s.sql_uses("on conflict"), "the INSERT should use ON CONFLICT")
    logged = s.query("SELECT COUNT(*) FROM trade_log WHERE trade_id = 'TRD-0415'").rows[0][0]
    expect.true(logged == 1, "TRD-0415 should be in the log once")
