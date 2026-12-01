import sqlite3

LOG = """
    INSERT INTO trade_log (trade_id, account_id, ticker, side, quantity, price, amount, trade_date)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT (trade_id) DO NOTHING
"""
CASH = "UPDATE cash_balances SET balance = balance + ? WHERE account_id = ?"
BOUGHT = """
    INSERT INTO positions (account_id, ticker, quantity) VALUES (?, ?, ?)
    ON CONFLICT (account_id, ticker) DO UPDATE SET quantity = quantity + excluded.quantity
"""
# A sale cannot use the upsert: SQLite checks `quantity >= 0` on the row it would insert, a negative
# quantity, before it finds the conflict. Reduce the position in place and check that it existed.
SOLD = "UPDATE positions SET quantity = quantity - ? WHERE account_id = ? AND ticker = ?"


def book_trade(connection, trade):
    """Write one trade inside the caller's open transaction.

    Returns "booked", or "skipped" if the trade id is already in the log. Raises sqlite3.Error when a
    constraint refuses a write, and ValueError when a row the trade must change does not exist.
    """
    sign = -1 if trade["side"] == "BUY" else 1
    amount = sign * round(trade["quantity"] * trade["price"], 2)
    logged = connection.execute(
        LOG,
        (trade["trade_id"], trade["account_id"], trade["ticker"], trade["side"],
         trade["quantity"], trade["price"], amount, trade["trade_date"]),
    )
    if logged.rowcount == 0:
        return "skipped"
    cash = connection.execute(CASH, (amount, trade["account_id"]))
    if cash.rowcount != 1:  # an UPDATE that matches no row is not an error: check it
        raise ValueError(f"no cash balance for account {trade['account_id']}")
    if trade["side"] == "BUY":
        connection.execute(BOUGHT, (trade["account_id"], trade["ticker"], trade["quantity"]))
    else:
        sold = connection.execute(SOLD, (trade["quantity"], trade["account_id"], trade["ticker"]))
        if sold.rowcount != 1:  # a sale of a security the account does not hold
            raise ValueError(f"account {trade['account_id']} holds no {trade['ticker']}")
    return "booked"


def load_trades(path, trades):
    """Book each trade in its own transaction, all or nothing; skip trades already in the log.

    Returns {"booked": [...], "skipped": [...], "rejected": [(trade_id, reason), ...]}.
    """
    summary = {"booked": [], "skipped": [], "rejected": []}
    connection = sqlite3.connect(path, isolation_level=None)  # no hidden BEGIN or COMMIT
    try:
        connection.execute("PRAGMA foreign_keys = ON")  # per connection, and before any BEGIN
        for trade in trades:
            try:
                connection.execute("BEGIN")
                outcome = book_trade(connection, trade)
                connection.execute("COMMIT")
            except (sqlite3.Error, ValueError) as error:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                summary["rejected"].append((trade["trade_id"], str(error)))
            else:
                summary[outcome].append(trade["trade_id"])
    finally:
        connection.close()
    return summary


if __name__ == "__main__":
    from ledger_tools import fresh_ledger

    fresh_ledger()
    morning = [
        {"trade_id": "TRD-0421", "account_id": "ACC0035", "ticker": "DNP", "side": "BUY",
         "quantity": 2000, "price": 134.35, "trade_date": "2026-10-30"},
        {"trade_id": "TRD-0424", "account_id": "ACC0055", "ticker": "MSG", "side": "BUY",
         "quantity": 10000, "price": 342.41, "trade_date": "2026-10-30"},
    ]
    print(load_trades("ledger.db", morning))
    print(load_trades("ledger.db", morning))  # the rerun skips what was booked
