import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

PAIRS = pd.read_csv("pairs.csv", parse_dates=["date"]).set_index("date")
_c = pd.read_csv("commodities.csv", parse_dates=["date"])
GOLD = _c[_c["commodity"] == "gold"].set_index("date")["price_usd"]


def reference_eg(y, x):
    """Independent: normal equations for the levels fit; the no-constant Dickey-Fuller step as explicit sums."""
    d = pd.concat([y.rename("y"), x.rename("x")], axis=1).dropna().sort_index()
    ly, lx = np.log(d["y"].to_numpy()), np.log(d["x"].to_numpy())
    X = np.column_stack([np.ones(len(lx)), lx])
    a, b = np.linalg.solve(X.T @ X, X.T @ ly)
    u = ly - a - b * lx
    num = sum(u[t - 1] * (u[t] - u[t - 1]) for t in range(1, len(u)))
    den = sum(u[t - 1] ** 2 for t in range(1, len(u)))
    gamma = num / den
    rss = sum((u[t] - u[t - 1] - gamma * u[t - 1]) ** 2 for t in range(1, len(u)))
    t_stat = gamma / math.sqrt(rss / (len(u) - 2) / den)
    return dict(slope=b, intercept=a, t=t_stat)


def reference_ratio(y, x, window):
    d = pd.concat([y.rename("y"), x.rename("x")], axis=1).dropna().sort_index()
    r = np.log(d).diff().iloc[1:]
    out = {}
    for end in range(window, len(r) + 1):
        part = r.iloc[end - window:end]
        X = np.column_stack([np.ones(window), part["x"].to_numpy()])
        out[part.index[-1]] = np.linalg.lstsq(X, part["y"].to_numpy(), rcond=None)[0][1]
    return pd.Series(out)


def eg_result(s, y, x, label):
    got = s.call("engle_granger", y, x)
    expect.true(isinstance(got, dict) and {"slope", "intercept", "t", "cointegrated"} <= set(got),
                f"`engle_granger({label})` should return a dict with 'slope', 'intercept', 't' and 'cointegrated', "
                f"but it returned {short(got)}.")
    expect.true(type(got["cointegrated"]).__name__ in ("bool", "bool_"),
                f'`engle_granger({label})["cointegrated"]` should be True or False, but it is {short(got["cointegrated"])}.')
    return got


def agree_eg(s, y, x, label, verdict):
    got, ref = eg_result(s, y, x, label), reference_eg(y, x)
    for key in ("slope", "intercept", "t"):
        expect.close(got[key], ref[key], kind="numerical", what=f'engle_granger({label})["{key}"]')
    expect.equal(bool(got["cointegrated"]), verdict, what=f'engle_granger({label})["cointegrated"]')


def agree_ratio(s, y, x, window, label):
    got, ref = s.call("rolling_hedge_ratio", y, x, window), reference_ratio(y, x, window)
    expect.true(isinstance(got, pd.Series), f"`rolling_hedge_ratio({label})` should return a Series indexed by date, "
                f"but it returned {short(got)}.")
    expect.equal(len(got), len(ref), what=f"len(rolling_hedge_ratio({label}))")
    expect.equal(pd.Timestamp(got.index[0]), ref.index[0], what=f"rolling_hedge_ratio({label}).index[0]")
    for day in (ref.index[0], ref.index[len(ref) // 2], ref.index[-1]):
        expect.close(got.loc[day], ref.loc[day], kind="numerical", what=f"rolling_hedge_ratio({label})[{day.date()}]")


def shifting_pair(seed, n=400):
    """x a random walk; y's daily log return is 0.6 x's for the first half and 1.4 x's after, plus noise."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2019-01-01", periods=n)
    rx = rng.normal(0, 0.01, n)
    beta = np.where(np.arange(n) < n // 2, 0.6, 1.4)
    ry = beta * rx + rng.normal(0, 0.006, n)
    return pd.Series(50 * np.exp(np.cumsum(ry)), index=dates), pd.Series(20 * np.exp(np.cumsum(rx)), index=dates)


@check("Selworth and Brackley: cointegrated", concept="qr.stationarity_intro",
       feedback="Regress the log of y on the log of x with an intercept; then regress the change of the residual on its "
       "previous value with no intercept, residual variance RSS / (m - 1); compare the t with -3.34.")
def holding_company(s):
    agree_eg(s, PAIRS["SELW"], PAIRS["BRKL"], 'pairs["SELW"], pairs["BRKL"]', True)


@check("Pellbrook and gold: not cointegrated", concept="qr.stationarity_intro",
       feedback="The same two regressions. A t above -3.34 means the residuals could still be a random walk: the levels "
       "relationship is not established, whatever its R-squared.")
def miner(s):
    agree_eg(s, PAIRS["PLBK"], GOLD, 'pairs["PLBK"], gold', False)


@check("Series on different dates are aligned", category="edge", concept="qr.stationarity_intro",
       feedback="Use only the dates both series have, in date order, before taking logs or residuals.")
def misaligned(s):
    y = PAIRS["SELW"].iloc[40:].copy()
    x = PAIRS["BRKL"].iloc[:-25].copy()
    x.iloc[100] = np.nan
    agree_eg(s, y, x, "selw_from_day_40, brkl_without_its_last_25_days_and_one_gap", True)


@check("Fewer than 30 common dates is refused", category="edge", concept="qr.stationarity_intro",
       feedback="The brief asks for ValueError when the two series share fewer than 30 dates.")
def too_few(s):
    expect.raises(ValueError, s.fn("engle_granger"), PAIRS["SELW"].iloc[:40], PAIRS["BRKL"].iloc[15:],
                  what="engle_granger(selw_first_40_days, brkl_from_day_16)")


def borderline_pair():
    """A slowly reverting gap whose Engle-Granger t falls between -3.34 and -2.86 (seed chosen for that, by search)."""
    rng = np.random.default_rng(20261250)
    n = 300
    dates = pd.bdate_range("2020-01-01", periods=n)
    x = np.log(20) + np.cumsum(rng.normal(0, 0.012, n))
    gap = np.zeros(n)
    for t in range(1, n):
        gap[t] = 0.95 * gap[t - 1] + rng.normal(0, 0.008)
    return pd.Series(np.exp(0.7 * x + gap + 0.5), index=dates), pd.Series(np.exp(x), index=dates)


@check("The Engle-Granger hurdle, not the Dickey-Fuller one", category="edge", concept="qr.stationarity_intro",
       feedback="Residuals from a fitted regression need a stricter hurdle than a raw series: -3.34 at 5%, not -2.86, "
       "because least squares chose the slope to make them look as stationary as possible.")
def borderline(s):
    y, x = borderline_pair()
    ref = reference_eg(y, x)
    assert -3.34 < ref["t"] < -2.86, ref["t"]
    agree_eg(s, y, x, "a pair whose t falls between the two critical values", False)


@check("Pellbrook's 126-day hedge ratio on gold", concept="qr.rolling_estimation",
       feedback="On the common dates, take daily log returns; for each date from the window-th return on, the OLS slope of "
       "y's returns on x's over the window returns ending that day, dated by that day.")
def pellbrook_ratio(s):
    agree_ratio(s, PAIRS["PLBK"], GOLD, 126, 'pairs["PLBK"], gold, 126')


@check("The rolling hedge ratio never uses a later price", concept="qr.look_ahead_bias",
       feedback="Each value may use prices up to its own date. A centred window, or a window labelled by its first day, "
       "puts later prices into a hedge ratio dated earlier.")
def no_lookahead(s):
    s.expect_no_lookahead("rolling_hedge_ratio", PAIRS["SELW"], PAIRS["BRKL"], 60)


@check("A hedge ratio that changes is followed", category="edge", concept="qr.rolling_estimation",
       feedback="On a pair whose true ratio jumps halfway, with misaligned dates and another window, the trailing window "
       "must match the slope over exactly the window returns ending on each date.")
def shifting(s):
    y, x = shifting_pair(20261216)
    agree_ratio(s, y.iloc[7:], x.iloc[:-3], 40, "a pair whose ratio jumps from 0.6 to 1.4, 40")


@check("Nothing passed in is changed", category="quality", concept="ds.pandas_rolling",
       feedback="Align into a new table; never sort, log or fill the caller's Series in place.")
def no_mutation(s):
    s.expect_no_mutation("engle_granger", PAIRS["SELW"].copy(), PAIRS["BRKL"].copy())
    s.expect_no_mutation("rolling_hedge_ratio", PAIRS["PLBK"].copy(), GOLD.copy(), 126)
