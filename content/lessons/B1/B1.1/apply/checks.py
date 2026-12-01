import csv

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

_CACHE = {}


def data():
    """tickers, dates, closes (T x n), the holdings rows and a quantity lookup, read with csv only."""
    if "data" not in _CACHE:
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        tickers = sorted({row["ticker"] for row in rows})
        dates = sorted({row["date"] for row in rows})
        close = {(row["date"], row["ticker"]): float(row["close"]) for row in rows}
        closes = np.array([[close[(d, t)] for t in tickers] for d in dates])
        with open("holdings.csv", encoding="utf-8", newline="") as handle:
            held = list(csv.DictReader(handle))
        accounts = sorted({row["account_id"] for row in held})
        Q = np.zeros((len(accounts), len(tickers)))
        for row in held:
            Q[accounts.index(row["account_id"]), tickers.index(row["ticker"])] = float(row["quantity"])
        _CACHE["data"] = (tickers, dates, closes, held, accounts, Q)
    tickers, dates, closes, held, accounts, Q = _CACHE["data"]
    return list(tickers), dates, closes.copy(), held, list(accounts), Q.copy()


def holdings_frame():
    return pd.read_csv("holdings.csv")


def expect_array(actual, expected, what, kind="closed_form"):
    expected = np.asarray(expected, dtype=float)
    if actual is None:
        raise CheckFailed(f"`{what}` gave None. A function with no `return` statement returns None.")
    if not isinstance(actual, np.ndarray):
        raise CheckFailed(f"`{what}` should give a NumPy array, but it gave {short(actual)} ({type(actual).__name__}).")
    if actual.shape != expected.shape:
        raise CheckFailed(f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}.")
    values = actual.astype(float)
    if np.isnan(values).any():
        index = tuple(int(i) for i in np.argwhere(np.isnan(values))[0])
        raise CheckFailed(f"`{what}{list(index)}` is nan. Did a division by a zero total, or a missing value, creep in?")
    for index in np.ndindex(expected.shape):
        expect.close(float(values[index]), float(expected[index]), kind=kind, what=f"{what}{list(index)}")


def the_matrix(s, tickers):
    result = s.call("quantity_matrix", holdings_frame(), tickers)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`quantity_matrix(holdings, tickers)` should return a pair `(accounts, Q)`, but it gave {short(result)}.")
    return result


TOY_Q = np.array([[100.0, 0.0, 50.0], [0.0, 200.0, 0.0]])
TOY_CLOSES = np.array([[10.0, 5.0, 20.0], [11.0, 5.0, 18.0], [11.0, 4.0, 18.0]])


@check(
    "quantity_matrix: one row per account, one column per ticker, zeros where nothing is held",
    concept="la.matrices",
    feedback="Pivot the holdings to accounts by tickers, put the columns in the order of `tickers` and the "
    "rows in ascending account order, and fill the tickers an account does not hold with 0.0.",
)
def quantities(s):
    tickers, dates, closes, held, accounts, Q = data()
    found_accounts, found_Q = the_matrix(s, tickers)
    expect.equal(list(found_accounts), accounts, what="accounts from quantity_matrix(holdings, tickers)")
    expect_array(found_Q, Q, "Q")


@check(
    "quantity_matrix: the columns follow the order of `tickers`",
    concept="la.vectors",
    feedback="Entry j of every vector and column j of every matrix must refer to the same ticker. Build the "
    "columns in the order you are given, not in the order the file happens to list them.",
)
def ticker_order(s):
    tickers, dates, closes, held, accounts, Q = data()
    backwards = tickers[::-1]
    found_accounts, found_Q = the_matrix(s, backwards)
    expect_array(found_Q, Q[:, ::-1], "Q (with tickers in reverse order)")


@check(
    "account_values: the book values at the last close tie out with the custodian to the cent",
    concept="la.vectors",
    feedback="An account's value is its quantities dotted with the prices: one dot product per row of `Q`, "
    "which is `Q` times the price vector.",
)
def values_tie_out(s):
    tickers, dates, closes, held, accounts, Q = data()
    custodian = np.zeros(len(accounts))
    for row in held:
        custodian[accounts.index(row["account_id"])] += float(row["market_value"])
    expect_array(s.call("account_values", Q, closes[-1]), custodian, "account_values(Q, closes[-1])", kind="money")


@check(
    "weights_at: each position's share of its own account, rows summing to one",
    concept="fin.portfolio_weights",
    feedback="A weight is a position's value over its account's total. Multiply each quantity by its own "
    "price (a `(n,)` price vector broadcasts across the rows of `Q`), then divide every row by its total, "
    "kept as a column with `keepdims=True` so that it lines up with the rows.",
)
def weights(s):
    expect_array(s.call("weights_at", TOY_Q, TOY_CLOSES[0]), [[0.5, 0.0, 0.5], [0.0, 1.0, 0.0]], "weights_at(Q, prices)")
    tickers, dates, closes, held, accounts, Q = data()
    W = s.call("weights_at", Q, closes[-1])
    expect_array(W.sum(axis=1) if isinstance(W, np.ndarray) else W, np.ones(len(accounts)), "weights_at(Q, closes[-1]).sum(axis=1)")


@check(
    "holdings_returns: the change in each account's value, from the start-of-day weights",
    concept="la.matrices",
    feedback="The weights that earn a day's return are those at the previous close. With them, the weights "
    "times the ticker returns is exactly the account's value at close t over its value at close t - 1, minus "
    "one. Weights at close t already contain the day's move.",
)
def returns_toy(s):
    expect_array(s.call("holdings_returns", TOY_Q, TOY_CLOSES, 1), [11 * 100 / 2000 + 18 * 50 / 2000 - 1, 0.0],
                 "holdings_returns(Q, closes, 1)")
    expect_array(s.call("holdings_returns", TOY_Q, TOY_CLOSES, 2), [0.0, -0.2], "holdings_returns(Q, closes, 2)")


@check(
    "holdings_returns: every account on the last day of data",
    concept="fin.simple_return",
    feedback="Each entry should be the account's value at the last close over its value at the close "
    "before, minus one. Ticker returns are `closes[t] / closes[t - 1] - 1`.",
)
def returns_book(s):
    tickers, dates, closes, held, accounts, Q = data()
    t = len(dates) - 1
    expected = (Q @ closes[t]) / (Q @ closes[t - 1]) - 1
    expect_array(s.call("holdings_returns", Q, closes, t), expected, "holdings_returns(Q, closes, 782)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.numpy_broadcasting",
    feedback="A hidden case asks for the first return in the history and for a day in the middle of it, on "
    "a book with a different number of accounts than tickers. The day's weights come from the row before the "
    "day asked about, and a per-account total must be a column to divide the rows.",
)
def other_days(s):
    tickers, dates, closes, held, accounts, Q = data()
    for t in (1, 400):
        expected = (Q @ closes[t]) / (Q @ closes[t - 1]) - 1
        expect_array(s.call("holdings_returns", Q, closes, t), expected, "holdings_returns(...)")
    narrow = Q[:5, :]
    keep = narrow.sum(axis=0) > 0
    small_Q, small_closes = narrow[:, keep], closes[:, keep]
    expected = (small_Q @ small_closes[200]) / (small_Q @ small_closes[199]) - 1
    expect_array(s.call("holdings_returns", small_Q, small_closes, 200), expected, "holdings_returns(...)")


@check(
    "Nothing you are given is modified",
    category="quality",
    concept="ds.numpy_arrays",
    feedback="Callers keep using their holdings table, quantities and prices after your function returns. "
    "Build new arrays (`Q * prices` already is one) rather than writing into the ones you were handed.",
)
def no_mutation(s):
    tickers, dates, closes, held, accounts, Q = data()
    s.expect_no_mutation("quantity_matrix", holdings_frame(), tickers)
    s.expect_no_mutation("weights_at", Q, closes[-1])
    s.expect_no_mutation("holdings_returns", Q, closes, 10)
