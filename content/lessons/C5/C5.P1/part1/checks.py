import numpy as np
import pandas as pd

from qcheck import check, expect, short

TX = pd.read_csv("transactions.csv")
CLOSES = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close").iloc[-1]


def reference(transactions, account, prices):
    """Lots by replaying quantities through a queue per ticker (oldest first)."""
    rows = transactions[transactions["account_id"] == account]
    queues = {}
    for _, row in rows.iterrows():
        if row["type"] == "BUY":
            queues.setdefault(row["ticker"], []).append({"acquired": row["date"], "quantity": float(row["quantity"]), "cost": float(row["price"])})
        elif row["type"] == "SELL":
            left = float(row["quantity"])
            queue = queues[row["ticker"]]
            while left > 1e-9:
                take = min(left, queue[0]["quantity"])
                queue[0]["quantity"] -= take
                left -= take
                if queue[0]["quantity"] <= 1e-9:
                    queue.pop(0)
    lots = [(t, q["acquired"], q["quantity"], q["cost"]) for t in sorted(queues) for q in queues[t] if q["quantity"] > 1e-9]
    lots = pd.DataFrame(lots, columns=["ticker", "acquired", "quantity", "cost"]).sort_values(["ticker", "acquired"]).reset_index(drop=True)
    cash = float(rows["amount"].sum())
    value = float(sum(q * prices[t] for t, q in zip(lots["ticker"], lots["quantity"])) + cash)
    return lots, cash, value


def compared(s, transactions, account, prices, label):
    got = s.call("build_book", transactions, account, prices)
    expect.true(isinstance(got, dict) and {"account", "currency", "lots", "cash", "prices", "value"} <= set(got),
                f"`build_book({label})` should return a dict with account, currency, lots, cash, prices and value; it returned {short(got)}.")
    lots, cash, value = reference(transactions, account, prices)
    mine = got["lots"]
    expect.true(isinstance(mine, pd.DataFrame) and {"ticker", "acquired", "quantity", "cost"} <= set(mine.columns),
                f"`build_book({label})['lots']` should be a DataFrame with ticker, acquired, quantity and cost; it is {short(mine)}.")
    mine = mine[["ticker", "acquired", "quantity", "cost"]].reset_index(drop=True)
    expect.equal(len(mine), len(lots), what=f"len(build_book({label})['lots'])")
    expect.equal(list(mine["ticker"]), list(lots["ticker"]), what=f"build_book({label})['lots']['ticker']")
    expect.equal([str(x)[:10] for x in mine["acquired"]], [str(x)[:10] for x in lots["acquired"]], what=f"build_book({label})['lots']['acquired']")
    expect.seq_close(list(mine["quantity"].astype(float)), list(lots["quantity"]), tol=1e-6, what=f"build_book({label})['lots']['quantity']")
    expect.seq_close(list(mine["cost"].astype(float)), list(lots["cost"]), tol=1e-9, what=f"build_book({label})['lots']['cost']")
    expect.close(float(got["cash"]), cash, kind="money", what=f"build_book({label})['cash']")
    expect.close(float(got["value"]), value, kind="money", what=f"build_book({label})['value']")
    held = got["prices"]
    expect.true(isinstance(held, pd.Series) and list(held.index) == sorted(set(lots["ticker"])),
                f"`build_book({label})['prices']` should be a Series of the held shares' prices, indexed by ticker in sorted order.")
    return got


@check("The Goldfarb Family Office's book", concept="opt.tax_aware",
       feedback="Replay the account's BUYs and SELLs in order: a BUY opens a lot, a SELL consumes that share's oldest open lots "
       "first; cash is the sum of every amount; value is the held shares at the latest closes plus cash.")
def goldfarb(s):
    got = compared(s, TX, "ACC0013", CLOSES, "transactions, 'ACC0013', closes")
    expect.equal(got["currency"], "USD", what="build_book(..., 'ACC0013', ...)['currency']")


@check("A rand trust and a sterling foundation", concept="port.weight_drift",
       feedback="The same replay for every account, in its own currency.")
def others(s):
    for account in ("ACC0021", "ACC0009"):
        compared(s, TX, account, CLOSES, f"transactions, '{account}', closes")


@check("book_weights: shares of the book, cash included", concept="port.weight_drift",
       feedback="Each held share's value over the book's value, and the cash as 'CASH', summing to one.")
def weights(s):
    book = s.call("build_book", TX, "ACC0013", CLOSES)
    got = s.call("book_weights", book)
    lots, cash, value = reference(TX, "ACC0013", CLOSES)
    expect.true(isinstance(got, pd.Series) and "CASH" in got.index, f"`book_weights(book)` should be a Series with a 'CASH' entry; it is {short(got)}.")
    expect.close(float(got.sum()), 1.0, tol=1e-9, what="book_weights(book).sum()")
    expect.close(float(got["CASH"]), cash / value, rel=1e-9, what="book_weights(book)['CASH']")
    ksc = float((lots.loc[lots["ticker"] == "KSC", "quantity"] * CLOSES["KSC"]).sum() / value)
    expect.close(float(got["KSC"]), ksc, rel=1e-9, what="book_weights(book)['KSC']")


def lifo_book(transactions, account, prices):
    rows = transactions[transactions["account_id"] == account]
    lots = {}
    for row in rows[rows["type"].isin(["BUY", "SELL"])].itertuples():
        book = lots.setdefault(row.ticker, [])
        if row.type == "BUY":
            book.append([row.date, float(row.quantity), float(row.price)])
        else:
            left = float(row.quantity)
            while left > 1e-9:
                if book[-1][1] <= left + 1e-9:
                    left -= book[-1][1]
                    book.pop()
                else:
                    book[-1][1] -= left
                    left = 0.0
    out = pd.DataFrame([(t, d, q, c) for t, b in lots.items() for d, q, c in b], columns=["ticker", "acquired", "quantity", "cost"])
    out = out.sort_values(["ticker", "acquired"]).reset_index(drop=True)
    held = prices.reindex(sorted(set(out["ticker"])))
    cash = float(rows["amount"].sum())
    return {"account": account, "currency": rows["currency"].iloc[0], "lots": out, "cash": cash, "prices": held,
            "value": float((out["quantity"] * held[out["ticker"]].to_numpy()).sum() + cash)}


def no_income_book(transactions, account, prices):
    book = s_reference_book(transactions, account, prices)
    rows = transactions[(transactions["account_id"] == account) & ~transactions["type"].isin(["DIVIDEND", "FEE"])]
    book["value"] -= book["cash"] - float(rows["amount"].sum())
    book["cash"] = float(rows["amount"].sum())
    return book


def s_reference_book(transactions, account, prices):
    lots, cash, value = reference(transactions, account, prices)
    rows = transactions[transactions["account_id"] == account]
    return {"account": account, "currency": rows["currency"].iloc[0], "lots": lots, "cash": cash,
            "prices": prices.reindex(sorted(set(lots["ticker"]))), "value": value}


@check("Your tests pass on your book", category="quality", concept="se.unit_tests",
       feedback="A test that fails on correct code asserts something that is not true: check the expected lots and cash by hand.")
def tests_pass(s):
    s.expect_tests_pass()


@check("Your tests notice sales matched against the newest lots", category="quality", concept="se.unit_tests",
       feedback="Write a test where a sale leaves different lots under first in, first out than under newest first: buy twice "
       "at different prices, sell part, and assert the cost of what is left.")
def catches_lifo(s):
    s.expect_tests_catch("build_book", lifo_book, "matches sales against the newest lots first")


@check("Your tests notice cash without dividends and fees", category="quality", concept="se.unit_tests",
       feedback="Write a test with a dividend and a fee in the history and assert the cash (or the value) exactly.")
def catches_income(s):
    s.expect_tests_catch("build_book", no_income_book, "leaves dividends and fees out of the cash")


@check("The records are left unchanged", category="quality", concept="opt.tax_aware",
       feedback="Read the transactions; never sort, filter or edit the caller's DataFrame in place.")
def no_mutation(s):
    s.expect_no_mutation("build_book", TX.copy(), "ACC0045", CLOSES.copy())


@check("Hidden check", hidden=True, category="edge", concept="opt.tax_aware",
       feedback="A hidden history in which sales cut across several lots, one share is sold out entirely and another is "
       "bought again after a sale. Only lots still held belong in the book, oldest consumed first.")
def hidden_history(s):
    rows = [("H1", "2024-01-02", "DEPOSIT", None, None, None, 100000.0, "EUR"),
            ("H1", "2024-01-05", "BUY", "AAA", 300, 10.0, -3000.0, "EUR"),
            ("H1", "2024-02-05", "BUY", "AAA", 200, 12.0, -2400.0, "EUR"),
            ("H1", "2024-02-06", "BUY", "BBB", 100, 50.0, -5000.0, "EUR"),
            ("H1", "2024-03-05", "SELL", "AAA", 350, 13.0, 4550.0, "EUR"),
            ("H1", "2024-04-01", "SELL", "BBB", 100, 55.0, 5500.0, "EUR"),
            ("H1", "2024-05-01", "BUY", "AAA", 50, 11.0, -550.0, "EUR"),
            ("H1", "2024-06-03", "DIVIDEND", "AAA", 150, 0.4, 60.0, "EUR"),
            ("H1", "2024-06-28", "FEE", None, None, None, -120.0, "EUR"),
            ("H2", "2024-01-02", "DEPOSIT", None, None, None, 900.0, "EUR"),
            ("H1", "2024-07-01", "SELL", "AAA", 120, 14.0, 1680.0, "EUR")]
    tx = pd.DataFrame(rows, columns=["account_id", "date", "type", "ticker", "quantity", "price", "amount", "currency"])
    compared(s, tx, "H1", pd.Series({"AAA": 15.0, "BBB": 60.0, "CCC": 9.0}), "hidden history")
