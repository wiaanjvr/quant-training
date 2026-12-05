import math

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from qcheck import check, expect, short

LEVELS = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
RETURNS = LEVELS.pct_change().iloc[1:]


def ref_rolling(r, window):
    x = np.asarray(r, dtype=float)
    out = np.full(len(x), np.nan)
    if len(x) >= window:
        out[window - 1:] = sliding_window_view(x, window).std(axis=1, ddof=1) * math.sqrt(252)
    return out


def ref_ewma(r, lam):
    """Explicit weights, not the recursion: the seed r_1^2 carries lam^(t-1), return k carries (1 - lam) lam^(t-k)."""
    x2 = np.asarray(r, dtype=float) ** 2
    n = len(x2)
    t = np.arange(n)
    power = t[:, None] - t[None, :]
    weights = np.where(power >= 0, (1 - lam) * lam ** np.clip(power, 0, None), 0.0)
    weights[:, 0] = lam ** t
    return np.sqrt(252 * weights @ x2)


def ref_autocorr(x, k):
    x = np.asarray(x, dtype=float)
    return float(np.corrcoef(x[k:], x[:-k])[0, 1])


def series(s, name, *args):
    got = s.call(name, *args)
    expect.true(isinstance(got, pd.Series), f"`{name}` should return a pandas Series, but it returned {short(got)}.")
    expect.true(len(got) == len(args[0]) and got.index.equals(args[0].index),
                f"`{name}` should return a Series on the same dates as `returns` ({len(args[0])} of them); it returned "
                f"{len(got)} values.")
    return got


def same_values(got, expected, what, index):
    got = np.asarray(got, dtype=float)
    nan_expected, nan_got = np.isnan(expected), np.isnan(got)
    if not nan_expected.any():
        expect.true(not nan_got.any(), f"`{what}` should have a value on every date, but it is NaN on {int(nan_got.sum())} "
                    f"of them, the first on {index[int(np.argmax(nan_got))].date()}.")
    expect.true((nan_expected == nan_got).all(),
                f"`{what}` should be NaN on exactly the first {int(nan_expected.sum())} dates, until the window fills; it is "
                f"NaN on {int(nan_got.sum())}.")
    worst = int(np.nanargmax(np.abs(got - expected)))
    expect.close(got[worst], expected[worst], rel=1e-9, tol=1e-12, what=f"{what} on {index[worst].date()}")


@check("Rolling 63-day volatility of the index", concept="risk.volatility_estimation",
       feedback="On each date: the sample standard deviation (ddof=1) of the 63 returns ending that day, times sqrt(252), "
       "and NaN until 63 returns exist.")
def rolling_index(s):
    same_values(series(s, "rolling_vol", RETURNS, 63), ref_rolling(RETURNS, 63), "rolling_vol(returns, 63)", RETURNS.index)


@check("A window longer than the record gives only NaN", category="edge", concept="ds.pandas_rolling",
       feedback="A 63-day volatility made from fewer than 63 returns is not a 63-day volatility: every value should be "
       "NaN when the window never fills.")
def rolling_short(s):
    short_returns = RETURNS.iloc[:40]
    got = series(s, "rolling_vol", short_returns, 63)
    expect.true(bool(np.isnan(np.asarray(got, dtype=float)).all()),
                "`rolling_vol(forty_returns, 63)` should be NaN on every date.")


@check("The firm's EWMA on the index", concept="risk.ewma",
       feedback="Seed the daily variance with the first squared return, update lam x yesterday + (1 - lam) x r^2 with no "
       "mean subtracted, and report sqrt(252 x variance). pandas' ewm(...).std() and adjust=True are different estimators.")
def ewma_index(s):
    got = series(s, "ewma_vol", RETURNS)
    same_values(got, ref_ewma(RETURNS, 0.94), "ewma_vol(returns)", RETURNS.index)


@check("The seed and another decay factor", concept="risk.ewma",
       feedback="The first value is the first return's size, |r_1| x sqrt(252); lam is a parameter, so the recursion must use "
       "the value given.")
def ewma_lam(s):
    r = pd.Series([0.01, -0.02, 0.03, 0.0, -0.015], index=pd.bdate_range("2026-01-05", periods=5))
    got = series(s, "ewma_vol", r, 0.5)
    # by hand: 1e-4; 0.5e-4 + 0.5 x 4e-4 = 2.5e-4; 1.25e-4 + 4.5e-4 = 5.75e-4; 2.875e-4; 1.4375e-4 + 1.125e-4
    daily = np.array([1e-4, 2.5e-4, 5.75e-4, 2.875e-4, 2.5625e-4])
    expect.seq_close(list(np.asarray(got, dtype=float)), list(np.sqrt(252 * daily)), tol=1e-12,
                     what="ewma_vol(five_returns, 0.5)")
    same_values(series(s, "ewma_vol", RETURNS, 0.97), ref_ewma(RETURNS, 0.97), "ewma_vol(returns, 0.97)", RETURNS.index)


@check("A decay factor outside (0, 1) is refused", category="edge", concept="risk.ewma",
       feedback="With lam = 1 the estimate never moves from its seed, and with lam = 0 it is just today's return: raise "
       "ValueError unless 0 < lam < 1.")
def ewma_bad_lam(s):
    fn = s.fn("ewma_vol")
    for lam in (1.0, 0.0, 1.2):
        expect.raises(ValueError, fn, RETURNS.iloc[:30], lam, what=f"ewma_vol(returns, {lam})")


@check("Nothing is known before it happens", category="edge", concept="risk.volatility_estimation",
       feedback="A value dated t may use only returns up to and including t: a centred window, a backwards fill or a "
       "statistic of the whole series leaks the future into the past.")
def no_lookahead(s):
    s.expect_no_lookahead("rolling_vol", RETURNS, 21)
    s.expect_no_lookahead("ewma_vol", RETURNS)


@check("Squared returns cluster; returns barely do", concept="risk.volatility_clustering",
       feedback="Use Series.autocorr(k) on the returns and on the squared returns for every lag from 1 to max_lag, an index "
       "named 'lag', and compare |autocorrelation of squares| with 1.96 / sqrt(n).")
def clustering_table(s):
    got = s.call("clustering", RETURNS, 6)
    expect.true(isinstance(got, pd.DataFrame) and {"returns", "squared", "squared_outside"} <= set(got.columns),
                f"`clustering(returns, 6)` should return a DataFrame with columns returns, squared and squared_outside; it "
                f"returned {short(got)}.")
    expect.true(list(got.index) == list(range(1, 7)) and got.index.name == "lag",
                f"`clustering(returns, 6)` should have the index 1 to 6, named 'lag'; it has {list(got.index)} named "
                f"{got.index.name!r}.")
    squared = RETURNS ** 2
    band = 1.96 / math.sqrt(len(RETURNS))
    for k in range(1, 7):
        expect.close(float(got.loc[k, "returns"]), ref_autocorr(RETURNS, k), rel=1e-9, tol=1e-12,
                     what=f"clustering(returns, 6).loc[{k}, 'returns']")
        expect.close(float(got.loc[k, "squared"]), ref_autocorr(squared, k), rel=1e-9, tol=1e-12,
                     what=f"clustering(returns, 6).loc[{k}, 'squared']")
        expect.equal(bool(got.loc[k, "squared_outside"]), abs(ref_autocorr(squared, k)) > band,
                     what=f"clustering(returns, 6).loc[{k}, 'squared_outside']")


@check("A series without clustering stays inside the band", category="edge", concept="risk.volatility_clustering",
       feedback="Independent returns should give squared-return autocorrelations inside the band nearly always; the band "
       "uses the number of returns given, 1.96 / sqrt(n).")
def no_clustering(s):
    rng = np.random.default_rng(20261202)
    r = pd.Series(rng.normal(0, 0.01, 3000), index=pd.bdate_range("2014-01-01", periods=3000))
    got = s.call("clustering", r, 3)
    expect.true(not bool(np.asarray(got["squared_outside"]).any()),
                "`clustering(independent_returns, 3)` flagged clustering in returns drawn independently: is the band "
                "1.96 / sqrt(n) with n the number of returns given?")


@check("The inputs are left as they were", category="quality", concept="ds.pandas_rolling",
       feedback="Work on new objects: squaring, sorting or filling the Series you were given changes the caller's data.")
def no_mutation(s):
    s.expect_no_mutation("rolling_vol", RETURNS.copy(), 21)
    s.expect_no_mutation("ewma_vol", RETURNS.copy())
    s.expect_no_mutation("clustering", RETURNS.copy(), 3)
