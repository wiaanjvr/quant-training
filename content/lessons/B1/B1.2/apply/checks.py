import csv
import time

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

FACTOR = 20
_CACHE = {}


def data():
    """clients, funds, tickers, F and H read with csv only, independently of the player's code."""
    if "data" not in _CACHE:
        with open("fund_positions.csv", encoding="utf-8", newline="") as handle:
            positions = list(csv.DictReader(handle))
        with open("fund_holdings.csv", encoding="utf-8", newline="") as handle:
            holdings = list(csv.DictReader(handle))
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            tickers = sorted({row["ticker"] for row in csv.DictReader(handle)})
        clients = sorted({row["client_id"] for row in positions})
        funds = sorted({row["fund_id"] for row in positions} | {row["fund_id"] for row in holdings})
        F = np.zeros((len(clients), len(funds)))
        for row in positions:
            F[clients.index(row["client_id"]), funds.index(row["fund_id"])] = float(row["value_usd"])
        H = np.zeros((len(funds), len(tickers)))
        for row in holdings:
            H[funds.index(row["fund_id"]), tickers.index(row["ticker"])] = float(row["weight"])
        _CACHE["data"] = (clients, funds, tickers, F, H)
    clients, funds, tickers, F, H = _CACHE["data"]
    return list(clients), list(funds), list(tickers), F.copy(), H.copy()


def loops(F, H):
    """The checks' own look-through: three loops, the definition of the product."""
    E = np.zeros((F.shape[0], H.shape[1]))
    for i in range(F.shape[0]):
        for k in range(H.shape[1]):
            total = 0.0
            for f in range(F.shape[1]):
                total += F[i, f] * H[f, k]
            E[i, k] = total
    return E


def expect_matrix(actual, expected, what, kind="closed_form"):
    expected = np.asarray(expected, dtype=float)
    if actual is None:
        raise CheckFailed(f"`{what}` gave None. A function with no `return` statement returns None.")
    if not isinstance(actual, np.ndarray):
        raise CheckFailed(f"`{what}` should give a NumPy array, but it gave {short(actual)} ({type(actual).__name__}).")
    if actual.shape != expected.shape:
        raise CheckFailed(f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}.")
    values = actual.astype(float)
    if np.isnan(values).any():
        index = [int(i) for i in np.argwhere(np.isnan(values))[0]]
        raise CheckFailed(f"`{what}{index}` is nan. A fund or family with nothing held should give zeros.")
    for index in np.ndindex(expected.shape):
        expect.close(float(values[index]), float(expected[index]), kind=kind, what=f"{what}{list(index)}")


def correct(F, H):
    return np.asarray(F, dtype=float) @ np.asarray(H, dtype=float)


def backwards(F, H):
    return np.asarray(H, dtype=float).transpose() @ np.asarray(F, dtype=float).transpose()


def no_borrowing(F, H):
    H = np.asarray(H, dtype=float)
    totals = H.sum(axis=1, keepdims=True)
    return np.asarray(F, dtype=float) @ (H / np.maximum(totals, 1.0))


def outcomes(s, implementation):
    return s.run_tests({"look_through": implementation})


@check(
    "holdings_matrix: funds by tickers, weights as published",
    concept="la.matrices",
    feedback="One row per fund and one column per ticker, in the orders you are given. A fund with no "
    "company holdings (the bond and gold products) is a row of zeros, and CPIT's row adds up to 1.2: weights "
    "are used exactly as published.",
)
def holdings(s):
    clients, funds, tickers, F, H = data()
    found = s.call("holdings_matrix", pd.read_csv("fund_holdings.csv"), funds, tickers)
    expect_matrix(found, H, "holdings_matrix(fund_holdings, funds, tickers)")
    backwards_funds = funds[::-1]
    found = s.call("holdings_matrix", pd.read_csv("fund_holdings.csv"), backwards_funds, tickers)
    expect_matrix(found, H[::-1], "holdings_matrix(fund_holdings, funds in reverse order, tickers)")


@check(
    "position_matrix: families by funds, in dollars",
    concept="la.matrices",
    feedback="One row per family and one column per fund, in the orders you are given, with 0.0 where a "
    "family does not hold a fund.",
)
def positions(s):
    clients, funds, tickers, F, H = data()
    found = s.call("position_matrix", pd.read_csv("fund_positions.csv"), clients, funds)
    expect_matrix(found, F, "position_matrix(fund_positions, clients, funds)", kind="money")


@check(
    "look_through: a small case worked by hand",
    concept="la.matrix_multiplication",
    feedback="Entry [i, k] is family i's dollars in each fund times that fund's weight in company k, added "
    "over the funds: families by funds, times funds by companies. The result has one row per family.",
)
def small(s):
    F = np.array([[1_000_000.0, 2_000_000.0, 500_000.0]])
    H = np.array([[0.05, 0.95, 0.0], [0.02, 0.98, 0.0], [0.0, 0.0, 0.0]])
    expect_matrix(s.call("look_through", F, H), [[90_000.0, 2_910_000.0, 0.0]], "look_through(F, H)", kind="money")


@check(
    "look_through: every family's dollars in every company",
    concept="la.matmul_shapes",
    feedback="(families x funds) times (funds x companies) is families x companies. The Marchetti family "
    "(C017) holds Pennant Financial through two index funds; its entry is the sum of both.",
)
def whole_book(s):
    clients, funds, tickers, F, H = data()
    E = s.call("look_through", F, H)
    expect_matrix(E, loops(F, H), "look_through(F, H)", kind="money")
    expect.close(float(E[clients.index("C017"), tickers.index("PNF")]), 732_128.0, kind="money",
                 what="look_through(F, H) for C017 and PNF")


@check(
    "look_through keeps cash, borrowing and bond funds out of the company totals",
    category="edge",
    concept="la.matrix_multiplication",
    feedback="A family's total company exposure is each fund holding times the sum of that fund's weights: "
    "0.97 for Halberd, 1.2 for the geared trust, 0 for the bond and gold products. Rescaling weights, or "
    "spreading a fund's value over its holdings by any other rule, changes these totals.",
)
def totals(s):
    clients, funds, tickers, F, H = data()
    E = s.call("look_through", F, H)
    expect_matrix(E.sum(axis=1) if isinstance(E, np.ndarray) else E, F @ H.sum(axis=1), "look_through(F, H).sum(axis=1)", kind="money")


@check(
    f"look_through is at least {FACTOR} times faster than a triple loop on 300 families",
    category="efficiency",
    concept="ds.numpy_vectorisation",
    feedback="Your Implement stage showed what a product does; NumPy's `@` does the same arithmetic in "
    "compiled code. A Python loop over families, funds and companies pays the interpreter's cost 108,000 "
    "times.",
)
def fast(s):
    clients, funds, tickers, F, H = data()
    big_F = np.tile(F, (38, 1))[:300]
    result = s.call("look_through", big_F, H)
    expect.true(isinstance(result, np.ndarray) and result.shape == (300, len(tickers)),
                "`look_through` should give a (300, 60) array for 300 families before its speed is worth measuring.")
    best = float("inf")
    for _ in range(3):
        start = time.perf_counter()
        loops(big_F, H)
        best = min(best, time.perf_counter() - start)
    yours = s.seconds("look_through", big_F, H)
    budget = best / FACTOR
    expect.true(
        yours <= budget,
        f"`look_through` took {yours * 1000:.2f} ms at best on 300 families. A triple loop took {best * 1000:.1f} "
        f"ms just now, so the limit is {budget * 1000:.2f} ms.",
    )


@check(
    "Your tests pass on a correct look-through",
    concept="se.unit_tests",
    feedback="Each `test_` function should call `look_through` on matrices you built by hand and assert the "
    "answer you worked out with a pencil. A test that fails on correct code asserts something untrue: check "
    "your expected values and their shape.",
)
def tests_sound(s):
    results = outcomes(s, correct)
    expect.true(len(results) >= 2, f"I found {len(results)} test function(s); the brief asks for at least two.")
    failed = [(name, message) for name, ok, message in results if not ok]
    if failed:
        name, message = failed[0]
        raise CheckFailed(f"`{name}` fails on a correct look-through ({message[:300]}).")


@check(
    "Your tests catch a product taken the wrong way round",
    concept="se.unit_tests",
    feedback="A product taken in the wrong order can run and return numbers. A test catches it only if it "
    "asserts the whole expected matrix, with its shape, on a case whose answer is not symmetric.",
)
def tests_catch_order(s):
    sound = {name for name, ok, _ in outcomes(s, correct) if ok}
    caught = [name for name, ok, _ in outcomes(s, backwards) if name in sound and not ok]
    expect.true(bool(sound), "None of your tests passes on a correct look-through, so none can tell it from a broken one.")
    expect.true(bool(caught), "Your tests all pass on a look-through that returns tickers by clients. No test notices.")


@check(
    "Your tests catch a look-through that loses the trust's borrowing",
    concept="se.unit_tests",
    feedback="The broken version rescales any fund whose weights add up to more than one. A test catches "
    "it only if one of its funds is geared, with weights adding up to more than one, and the expected "
    "exposure keeps the borrowing.",
)
def tests_catch_gearing(s):
    sound = {name for name, ok, _ in outcomes(s, correct) if ok}
    caught = [name for name, ok, _ in outcomes(s, no_borrowing) if name in sound and not ok]
    expect.true(bool(sound), "None of your tests passes on a correct look-through, so none can tell it from a broken one.")
    expect.true(bool(caught), "Your tests all pass on a look-through that scales a geared fund's weights back to one. No test notices.")
