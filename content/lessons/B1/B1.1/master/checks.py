import csv

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

_CACHE = {}
SCENARIO = {"Energy": -0.15, "Materials": -0.08, "Utilities": 0.02}
SECOND = {"Financials": -0.10, "Real Estate": -0.06, "Technology": 0.03}


def data():
    """tickers, last closes, sector of each ticker, sorted sectors and Q (accounts x tickers), via csv only."""
    if "data" not in _CACHE:
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        tickers = sorted({row["ticker"] for row in rows})
        last_date = max(row["date"] for row in rows)
        last = {row["ticker"]: float(row["close"]) for row in rows if row["date"] == last_date}
        with open("securities.csv", encoding="utf-8", newline="") as handle:
            sector_of = {row["ticker"]: row["sector"] for row in csv.DictReader(handle)}
        with open("holdings.csv", encoding="utf-8", newline="") as handle:
            held = list(csv.DictReader(handle))
        accounts = sorted({row["account_id"] for row in held})
        Q = np.zeros((len(accounts), len(tickers)))
        for row in held:
            Q[accounts.index(row["account_id"]), tickers.index(row["ticker"])] = float(row["quantity"])
        _CACHE["data"] = (tickers, np.array([last[t] for t in tickers]), sector_of, sorted(set(sector_of.values())), accounts, Q)
    tickers, prices, sector_of, sectors, accounts, Q = _CACHE["data"]
    return list(tickers), prices.copy(), dict(sector_of), list(sectors), list(accounts), Q.copy()


def reference_pnl(Q, prices, tickers, sector_of, scenario):
    """Position by position: quantity x price x the shock of the ticker's sector, added per account."""
    pnl = np.zeros(Q.shape[0])
    for i in range(Q.shape[0]):
        for j, ticker in enumerate(tickers):
            pnl[i] += Q[i, j] * prices[j] * scenario.get(sector_of[ticker], 0.0)
    return pnl


def expect_array(actual, expected, what, kind="closed_form"):
    expected = np.asarray(expected, dtype=float)
    if actual is None:
        raise CheckFailed(f"`{what}` gave None. A function with no `return` statement returns None.")
    if not isinstance(actual, np.ndarray):
        raise CheckFailed(f"`{what}` should give a NumPy array, but it gave {short(actual)} ({type(actual).__name__}).")
    if actual.shape != expected.shape:
        raise CheckFailed(f"`{what}` has shape {actual.shape}; it should have shape {expected.shape}.")
    for index in np.ndindex(expected.shape):
        expect.close(float(actual[index]), float(expected[index]), kind=kind, what=f"{what}{list(index)}")


def pair(s, *args):
    result = s.call("sector_matrix", *args)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`sector_matrix(securities, tickers)` should return a pair `(sectors, S)`, but it gave {short(result)}.")
    return result


def the_book(s):
    tickers, prices, sector_of, sectors, accounts, Q = data()
    found_sectors, S = pair(s, pd.read_csv("securities.csv"), tickers)
    return tickers, prices, sector_of, list(found_sectors), S, accounts, Q


@check(
    "sector_matrix: one row per ticker, one column per sector, a single 1 in each row",
    concept="la.matrices",
    feedback="Row j belongs to tickers[j] and column s to sectors[s], with the sectors in alphabetical order. "
    "Put a 1 where the ticker's sector is and 0 everywhere else, so that each row adds up to exactly one.",
)
def sectors_matrix(s):
    tickers, prices, sector_of, sectors, accounts, Q = data()
    found_sectors, S = pair(s, pd.read_csv("securities.csv"), tickers)
    expect.equal(list(found_sectors), sectors, what="sectors")
    expected = np.array([[1.0 if sector_of[t] == name else 0.0 for name in sectors] for t in tickers])
    expect_array(S, expected, "S")


@check(
    "shock_vector: the scenario in the order of the sectors, zero where unmentioned",
    concept="la.vectors",
    feedback="Entry s of the vector belongs to sectors[s]. Read each sector's shock from the dictionary, with "
    "0.0 for sectors the scenario does not name.",
)
def shocks(s):
    tickers, prices, sector_of, sectors, accounts, Q = data()
    expected = [SCENARIO.get(name, 0.0) for name in sectors]
    expect_array(s.call("shock_vector", SCENARIO, sectors), expected, "shock_vector(scenario, sectors)")


@check(
    "shock_vector refuses a sector it does not know",
    category="edge",
    concept="la.vectors",
    feedback="A mistyped sector such as 'Energie' matches nothing, so it would silently shock nothing and the "
    "scenario would look harmless. Check every key against `sectors` and raise `ValueError`.",
)
def typo(s):
    tickers, prices, sector_of, sectors, accounts, Q = data()
    expect.raises(ValueError, s.fn("shock_vector"), {"Energie": -0.15}, sectors,
                  what="shock_vector({'Energie': -0.15}, sectors)")
    expect.raises(ValueError, s.fn("shock_vector"), {"Energy": -0.15, "utilities": 0.02}, sectors,
                  what="shock_vector({'Energy': -0.15, 'utilities': 0.02}, sectors)")


@check(
    "scenario_pnl: a small book worked by hand",
    concept="la.matrices",
    feedback="Each ticker's scenario return is its sector's shock (S times the shocks). Each position's loss "
    "is quantity x price x that return, and an account's result is the sum over its positions: a "
    "matrix-vector product with Q.",
)
def toy(s):
    S = np.array([[1.0, 0.0], [1.0, 0.0], [0.0, 1.0]])
    Q = np.array([[100.0, 0.0, 10.0], [0.0, 50.0, 50.0]])
    prices = np.array([20.0, 40.0, 100.0])
    shocks = np.array([-0.10, 0.05])
    expect_array(s.call("scenario_pnl", Q, prices, S, shocks), [-200.0 + 50.0, -200.0 + 250.0],
                 "scenario_pnl(Q, prices, S, shocks)", kind="money")


@check(
    "scenario_pnl: Ingrid's example on the whole book, to the cent",
    concept="fin.portfolio_weights",
    feedback="Every account's result is the sum, over its positions, of quantity x last close x the shock of "
    "the position's sector, in the account's own currency.",
)
def book(s):
    tickers, prices, sector_of, sectors, S, accounts, Q = the_book(s)
    shocks = np.array([SCENARIO.get(name, 0.0) for name in sectors])
    expected = reference_pnl(Q, prices, tickers, sector_of, SCENARIO)
    expect_array(s.call("scenario_pnl", Q, prices, S, shocks), expected, "scenario_pnl(Q, prices, S, shocks)", kind="money")


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="la.linear_combinations",
    feedback="A hidden case adds two scenarios together and scales one of them. The losses must add and scale "
    "in exactly the same way, which they do whenever each step is a matrix times a vector. A step that is "
    "not linear (a rounding, a maximum, a total taken in the middle) breaks this.",
)
def linear(s):
    tickers, prices, sector_of, sectors, S, accounts, Q = the_book(s)
    a = np.array([SCENARIO.get(name, 0.0) for name in sectors])
    b = np.array([SECOND.get(name, 0.0) for name in sectors])
    pnl_a = s.call("scenario_pnl", Q, prices, S, a)
    pnl_b = s.call("scenario_pnl", Q, prices, S, b)
    combined = {**SCENARIO, **SECOND}
    expect_array(s.call("scenario_pnl", Q, prices, S, a + b), reference_pnl(Q, prices, tickers, sector_of, combined),
                 "scenario_pnl(...)", kind="money")
    expect_array(s.call("scenario_pnl", Q, prices, S, a + b), np.asarray(pnl_a) + np.asarray(pnl_b), "scenario_pnl(...)", kind="money")
    expect_array(s.call("scenario_pnl", Q, prices, S, 2.5 * a), 2.5 * np.asarray(pnl_a), "scenario_pnl(...)", kind="money")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.matrices",
    feedback="A hidden case passes a shorter ticker list in a different order. Rows of S follow `tickers` "
    "exactly, while the columns are still every sector in `securities`, alphabetically, including sectors "
    "none of those tickers belongs to.",
)
def other_tickers(s):
    tickers, prices, sector_of, sectors, accounts, Q = data()
    chosen = ["YRP", "BWS", "ABE", "MDO", "HBR", "AVP", "GRB"]
    found_sectors, S = pair(s, pd.read_csv("securities.csv"), chosen)
    expect.equal(list(found_sectors), sectors, what="sectors")
    expected = np.array([[1.0 if sector_of[t] == name else 0.0 for name in sectors] for t in chosen])
    expect_array(S, expected, "S")
    columns = [tickers.index(t) for t in chosen]
    small_Q, small_prices = Q[:, columns], prices[columns]
    shocks = np.array([SCENARIO.get(name, 0.0) for name in sectors])
    expected = reference_pnl(small_Q, small_prices, chosen, sector_of, SCENARIO)
    expect_array(s.call("scenario_pnl", small_Q, small_prices, S, shocks), expected, "scenario_pnl(...)", kind="money")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="la.vectors",
    feedback="A hidden case runs an empty scenario and one that names every sector. An empty scenario is the "
    "zero vector and must change nothing; shocks for all sectors at once must each land on their own sector.",
)
def empty_and_full(s):
    tickers, prices, sector_of, sectors, S, accounts, Q = the_book(s)
    zero = s.call("shock_vector", {}, sectors)
    expect_array(zero, np.zeros(len(sectors)), "shock_vector({}, sectors)")
    expect_array(s.call("scenario_pnl", Q, prices, S, zero), np.zeros(len(accounts)), "scenario_pnl(...)", kind="money")
    everything = {name: -0.01 * (k + 1) for k, name in enumerate(sectors)}
    expect_array(s.call("shock_vector", everything, sectors), [-0.01 * (k + 1) for k in range(len(sectors))], "shock_vector(...)")
