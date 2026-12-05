import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

FERRAND = [0.28, -0.16, 0.24, -0.05, 0.19]
_DATES = pd.bdate_range("2026-03-02", periods=6)
PRICES = pd.Series([84.20, 85.10, 83.95, 86.40, 86.40, 88.05], index=_DATES)


def _path(n, seed):
    rng = np.random.default_rng(seed)
    return pd.Series(100 * np.cumprod(1 + rng.normal(0.0003, 0.012, n)), index=pd.bdate_range("2024-01-01", periods=n))


def averages(s, returns, ppy, label):
    got = s.call("average_returns", returns, ppy)
    expect.true(isinstance(got, dict) and {"arithmetic", "geometric", "drag"} <= set(got),
                f"`average_returns({label})` should return a dict with 'arithmetic', 'geometric' and 'drag', "
                f"but it returned {short(got)}.")
    return got


def reference_averages(returns, ppy):
    total = 1.0
    for r in returns:
        total *= 1 + r
    arithmetic = sum(returns) / len(returns) * ppy
    geometric = total ** (ppy / len(returns)) - 1
    return arithmetic, geometric


def twr(s, values, flows, label):
    got = s.call("time_weighted_return", values, flows)
    expect.true(isinstance(got, (int, float, np.floating)) and not isinstance(got, bool),
                f"`time_weighted_return({label})` should return a number, but it returned {short(got)}.")
    return float(got)


@check("log_returns: values, name and dates", concept="port.log_returns",
       feedback="Each log return is ln(P_t / P_t-1), dated on the day it ends. The first date has no previous price, "
       "so it is not in the result, and the Series is named 'log_return'.")
def log_values(s):
    got = s.call("log_returns", PRICES)
    expect.true(isinstance(got, pd.Series), f"`log_returns(prices)` should return a pandas Series, but it returned {short(got)}.")
    expect.true(got.name == "log_return", f"The Series should be named 'log_return', but its name is {got.name!r}.")
    expect.true(list(got.index) == list(_DATES[1:]),
                f"`log_returns(prices)` should be indexed by the five dates after the first; it has {len(got)} entries "
                f"starting {short(list(got.index)[:2])}.")
    expected = [math.log(b / a) for a, b in zip(PRICES.iloc[:-1], PRICES.iloc[1:])]
    expect.seq_close(got.to_numpy(), expected, tol=1e-12, what="log_returns(prices)")


@check("Log returns add up to the log of the whole period's growth", category="numerical", concept="port.log_returns",
       feedback="Over any stretch of time, the sum of the log returns is ln(last price / first price). If yours do not "
       "add up, they are not log returns of consecutive prices.")
def additive(s):
    prices = _path(300, 20261201)
    got = s.call("log_returns", prices)
    expect.close(float(np.sum(got)), math.log(prices.iloc[-1] / prices.iloc[0]), tol=1e-10,
                 what="log_returns(prices).sum()")


@check("Ferrand's five calendar years", concept="port.arithmetic_geometric",
       feedback="The arithmetic mean averages the five returns; the geometric mean is the constant yearly return that "
       "compounds to the same five-year growth: (product of (1 + R)) to the power 1/5, less one.")
def ferrand(s):
    got = averages(s, FERRAND, 1, "ferrand, 1")
    arithmetic, geometric = reference_averages(FERRAND, 1)
    expect.close(got["arithmetic"], arithmetic, kind="closed_form", what="average_returns(ferrand, 1)['arithmetic']")
    expect.close(got["geometric"], geometric, kind="closed_form", what="average_returns(ferrand, 1)['geometric']")
    expect.close(got["drag"], arithmetic - geometric, kind="closed_form", what="average_returns(ferrand, 1)['drag']")


@check("Daily returns are annualised with 252", concept="stat.annualisation",
       feedback="With periods_per_year = 252, the arithmetic mean is the daily mean times 252, and the compound return "
       "raises the growth factor to 252 / n, where n is the number of daily returns.")
def daily(s):
    returns = _path(400, 20261202).pct_change().dropna()
    got = averages(s, returns, 252, "daily_returns, 252")
    arithmetic, geometric = reference_averages(list(returns), 252)
    expect.close(got["arithmetic"], arithmetic, kind="closed_form", what="average_returns(daily_returns, 252)['arithmetic']")
    expect.close(got["geometric"], geometric, kind="closed_form", what="average_returns(daily_returns, 252)['geometric']")


@check("Equal returns every period: no drag; lists, arrays and Series all work", category="edge",
       concept="port.arithmetic_geometric",
       feedback="When every period's return is the same, compounding and averaging agree and the drag is zero. Convert "
       "the input with np.asarray so a list, an array and a Series give the same answer.")
def no_drag(s):
    for form, label in ((list([0.06] * 4), "a list"), (np.full(4, 0.06), "an array"), (pd.Series([0.06] * 4), "a Series")):
        got = averages(s, form, 1, f"four years of 0.06 as {label}, 1")
        expect.close(got["arithmetic"], 0.06, kind="closed_form", what=f"average_returns(four years of 0.06 as {label}, 1)['arithmetic']")
        expect.close(got["geometric"], 0.06, kind="closed_form", what=f"average_returns(four years of 0.06 as {label}, 1)['geometric']")
        expect.close(got["drag"], 0.0, tol=1e-12, what=f"average_returns(four years of 0.06 as {label}, 1)['drag']")


@check("With no flows, the TWR is the growth in value", concept="port.twr",
       feedback="When nothing is paid in or out after the first day, chaining the daily returns gives the last value "
       "over the first, less one.")
def no_flows(s):
    values = _path(60, 20261203) * 1_000
    flows = pd.Series(0.0, index=values.index)
    flows.iloc[0] = values.iloc[0]
    expect.close(twr(s, values, flows, "values, flows"), values.iloc[-1] / values.iloc[0] - 1, kind="closed_form",
                 what="time_weighted_return(values, flows)")


@check("A deposit and a withdrawal, by hand", concept="port.twr",
       feedback="Each day's return is (value - that day's flow) / previous value - 1: the flow arrives at the close and "
       "earned nothing. Chain the daily returns by multiplying their growth factors.")
def by_hand(s):
    dates = pd.bdate_range("2026-06-01", periods=5)
    values = pd.Series([1_000_000.0, 1_520_000.0, 1_505_000.0, 1_310_000.0, 1_323_100.0], index=dates)
    flows = pd.Series([1_000_000.0, 500_000.0, 0.0, -200_000.0, 0.0], index=dates)
    expected = (1_020_000 / 1_000_000) * (1_505_000 / 1_520_000) * (1_510_000 / 1_505_000) * (1_323_100 / 1_310_000) - 1
    expect.close(twr(s, values, flows, "values, flows"), expected, kind="closed_form", what="time_weighted_return(values, flows)")


@check("The opening investment is not a return", category="edge", concept="port.twr",
       feedback="The first date's flow opened the account; there is no earlier value to measure it against, so it "
       "enters no daily return. The TWR must not change if the first day's flow is recorded differently.")
def opening(s):
    dates = pd.bdate_range("2026-06-01", periods=4)
    values = pd.Series([500_000.0, 507_500.0, 498_000.0, 503_000.0], index=dates)
    first = twr(s, values, pd.Series([500_000.0, 0.0, 0.0, 0.0], index=dates), "values, flows")
    second = twr(s, values, pd.Series([0.0, 0.0, 0.0, 0.0], index=dates), "values, no flows")
    expect.close(first, 503_000 / 500_000 - 1, kind="closed_form", what="time_weighted_return(values, flows)")
    expect.close(second, first, kind="closed_form", what="time_weighted_return(values, flows without the opening deposit)")


@check("Inputs are left unchanged", category="quality", concept="port.twr",
       feedback="Build new objects; never write into the Series or list you were given.")
def no_mutation(s):
    dates = pd.bdate_range("2026-06-01", periods=5)
    values = pd.Series([1_000_000.0, 1_520_000.0, 1_505_000.0, 1_310_000.0, 1_323_100.0], index=dates)
    flows = pd.Series([1_000_000.0, 500_000.0, 0.0, -200_000.0, 0.0], index=dates)
    s.expect_no_mutation("time_weighted_return", values, flows)
    s.expect_no_mutation("log_returns", PRICES.copy())
    s.expect_no_mutation("average_returns", list(FERRAND), 1)
