import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

KEYS = {"daily_vol", "horizon_vol", "variance_ratio", "daily_kurtosis", "horizon_kurtosis", "iid_kurtosis", "size_autocorrelation"}


def index_levels():
    return pd.read_csv("index.csv", index_col="date")["level"]


def regimes():
    return pd.read_csv("regimes.csv", index_col="date")["regime"]


def simple(levels):
    v = [float(x) for x in levels]
    return [b / a - 1 for a, b in zip(v, v[1:])]


def sample_var(x):
    m = sum(x) / len(x)
    return sum((v - m) ** 2 for v in x) / (len(x) - 1)


def excess(x):
    m = sum(x) / len(x)
    m2 = sum((v - m) ** 2 for v in x) / len(x)
    return sum((v - m) ** 4 for v in x) / len(x) / m2**2 - 3


def corr(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    return cov / math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))


def reference(levels, h):
    """Written out with lists: every h-th level from the first, its returns, and each statistic by its formula."""
    v = [float(x) for x in levels]
    daily = simple(v)
    longer = simple(v[::h])
    size = [abs(r) for r in daily]
    return {
        "daily_vol": math.sqrt(sample_var(daily) * 252),
        "horizon_vol": math.sqrt(sample_var(longer) * 252 / h),
        "variance_ratio": sample_var(longer) / (h * sample_var(daily)),
        "daily_kurtosis": excess(daily),
        "horizon_kurtosis": excess(longer),
        "iid_kurtosis": excess(daily) / h,
        "size_autocorrelation": corr(size[1:], size[:-1]),
    }


def report(s, levels, h, what):
    got = s.call("horizon_report", levels, h)
    expect.true(isinstance(got, dict) and set(got) == KEYS, f"`{what}` should be a dict with the keys {sorted(KEYS)}, but it is {short(got)}.")
    return got


def synthetic(seed, n, scale):
    """An independent, identically distributed path: normal daily returns, nothing to cluster."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2021-01-04", periods=n).strftime("%Y-%m-%d")
    return pd.Series(100 * np.cumprod(1 + rng.normal(0.0003, scale, n)), index=dates)


@check("horizon_returns: days 0, h, 2h ..., indexed by end date", concept="prob.standard_deviation",
       feedback="Keep every h-th price starting with the first, then take the return between consecutive kept prices. "
       "Overlapping windows (a rolling h-day return every day) are not independent of each other, and the brief "
       "asks for non-overlapping ones.")
def horizons(s):
    levels = index_levels()
    for h in (5, 10):
        got = s.call("horizon_returns", levels, h)
        expect.true(isinstance(got, pd.Series), f"`horizon_returns(levels, {h})` should be a Series, but it is {short(got)}.")
        want = simple(list(levels)[::h])
        expect.equal(len(got), len(want), what=f"len(horizon_returns(levels, {h}))")
        expect.seq_close(list(got.to_numpy()), want, tol=1e-12, what=f"horizon_returns(levels, {h})")
        expect.equal(str(got.index[0])[:10], str(levels.index[h])[:10], what=f"horizon_returns(levels, {h}).index[0]")


@check("A final stretch shorter than h days is left out", category="edge", concept="prob.standard_deviation",
       feedback="With 783 prices and h = 21, the kept prices are days 0, 21, ..., 777: 37 complete returns. The last "
       "five days do not make a 21-day return and must not appear as one.")
def ragged(s):
    levels = index_levels()
    got = s.call("horizon_returns", levels, 21)
    expect.equal(len(got), 37, what="len(horizon_returns(levels, 21))")
    expect.close(float(got.iloc[-1]), simple(list(levels)[::21])[-1], kind="closed_form", what="horizon_returns(levels, 21).iloc[-1]")


@check("Daily and horizon volatility, annualised", concept="prob.standard_deviation",
       feedback="Annualise a daily standard deviation with the square root of 252, and an h-day one with the square "
       "root of 252 / h: a year holds 252 / h periods of h days. Both use the sample standard deviation, `ddof=1`.")
def vols(s):
    levels = index_levels()
    for h in (5, 10):
        want = reference(levels, h)
        got = report(s, levels, h, f"horizon_report(levels, {h})")
        for key in ("daily_vol", "horizon_vol"):
            expect.close(got[key], want[key], kind="closed_form", what=f"horizon_report(levels, {h})['{key}']")


@check("The variance ratio is close to 1 at 5 and 10 days", concept="prob.variance",
       feedback="Under the square-root-of-time rule, the variance of an h-day return is h times the daily variance. "
       "The ratio divides the measured h-day variance by h times the daily one, both with `ddof=1`; it is about 1 "
       "for the index.")
def ratio(s):
    levels = index_levels()
    for h in (5, 10):
        expect.close(report(s, levels, h, f"horizon_report(levels, {h})")["variance_ratio"], reference(levels, h)["variance_ratio"],
                     kind="closed_form", what=f"horizon_report(levels, {h})['variance_ratio']")


@check("Five-day kurtosis against what independent days would give", concept="prob.moments",
       feedback="Use the excess kurtosis as `scipy.stats.kurtosis` computes it by default, on the daily returns and on "
       "the h-day returns. Independent, identical days would give the daily figure divided by h.")
def kurtosis(s):
    levels = index_levels()
    want = reference(levels, 5)
    got = report(s, levels, 5, "horizon_report(levels, 5)")
    for key in ("daily_kurtosis", "horizon_kurtosis", "iid_kurtosis"):
        expect.close(got[key], want[key], kind="closed_form", what=f"horizon_report(levels, 5)['{key}']")


@check("The size of one day's move predicts the next", concept="prob.fat_tails",
       feedback="Take the absolute daily returns and correlate each with the previous day's: `returns.abs().autocorr()`. "
       "The signed returns are almost uncorrelated; their sizes are not.")
def sizes(s):
    levels = index_levels()
    expect.close(report(s, levels, 5, "horizon_report(levels, 5)")["size_autocorrelation"], reference(levels, 5)["size_autocorrelation"],
                 kind="closed_form", what="horizon_report(levels, 5)['size_autocorrelation']")


@check("Volatility by regime, from 11% to 37%", concept="prob.standard_deviation",
       feedback="Label each daily return with the regime of the date it ends on, then take the sample standard "
       "deviation in each regime, times the square root of 252.")
def by_regime(s):
    levels, labels = index_levels(), regimes()
    got = s.call("regime_volatility", levels, labels)
    expect.true(isinstance(got, dict) and set(got) == {"bull", "bear", "calm", "high_volatility"},
                f"`regime_volatility(levels, regimes)` should be a dict with the four regimes as keys, but it is {short(got)}.")
    daily = simple(levels)
    for regime in got:
        x = [r for r, d in zip(daily, levels.index[1:]) if labels[d] == regime]
        expect.close(got[regime], math.sqrt(sample_var(x) * 252), kind="closed_form", what=f"regime_volatility(levels, regimes)['{regime}']")


@check("Hidden check", hidden=True, category="numerical", concept="prob.variance",
       feedback="A hidden case uses another price series, of a different length, at a short horizon. Every figure must "
       "come from the prices and the horizon you are given.")
def other_series(s):
    prices = synthetic(20261201, 610, 0.013)
    want = reference(prices, 4)
    got = report(s, prices, 4, "another series")
    for key in KEYS:
        expect.close(got[key], want[key], kind="closed_form", what=f"another series, {key}")


@check("Hidden check", hidden=True, category="edge", concept="prob.moments",
       feedback="A hidden case uses the shortest possible horizon, where the h-day returns are the daily returns "
       "themselves: the variance ratio is then exactly 1, and the horizon and independent-day kurtosis equal the daily "
       "kurtosis.")
def one_day(s):
    prices = synthetic(20261202, 300, 0.01)
    got = report(s, prices, 1, "h = 1")
    expect.close(got["variance_ratio"], 1.0, kind="closed_form", what="variance_ratio at h = 1")
    expect.close(got["horizon_kurtosis"], got["daily_kurtosis"], kind="closed_form", what="horizon_kurtosis at h = 1")
    expect.close(got["iid_kurtosis"], got["daily_kurtosis"], kind="closed_form", what="iid_kurtosis at h = 1")
    expect.close(got["horizon_vol"], got["daily_vol"], kind="closed_form", what="horizon_vol at h = 1")


@check("Hidden check", hidden=True, category="edge", concept="prob.standard_deviation",
       feedback="A hidden case passes a holding's prices for part of the period with labels covering more dates than "
       "the prices, and checks that the inputs are unchanged. Align the labels to the return dates rather than by "
       "position, and work on new objects instead of changing the inputs.")
def alignment(s):
    levels, labels = index_levels(), regimes()
    part = levels.iloc[300:520] * 1.7
    got = s.expect_no_mutation("regime_volatility", part.copy(), labels.copy())
    daily = simple(part)
    for regime in got:
        x = [r for r, d in zip(daily, part.index[1:]) if labels[d] == regime]
        expect.close(got[regime], math.sqrt(sample_var(x) * 252), kind="closed_form", what=f"part of the period, '{regime}'")
    s.expect_no_mutation("horizon_report", part.copy(), 5)
