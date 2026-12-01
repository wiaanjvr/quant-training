import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

MODELS = pd.read_csv("model_portfolios.csv", index_col="date", parse_dates=True)
BALANCED = MODELS["balanced"]
KEYS = ["since_launch", "annual_return", "arithmetic_annual", "annual_volatility", "median_daily", "q05_daily",
        "skewness", "excess_kurtosis"]
SHORT = pd.Series([100.0, 101.0, 99.5, 100.2, 102.0, 101.1])


def reference(values):
    """Every figure from first principles on a plain array, independently of pandas and scipy."""
    v = np.asarray(values, dtype=float)
    r = v[1:] / v[:-1] - 1
    n = len(r)
    total = v[-1] / v[0] - 1
    mean = r.sum() / n
    dev = r - mean
    srt = np.sort(r)
    h = (n - 1) * 0.05
    lo = math.floor(h)
    m2, m3, m4 = (dev**2).mean(), (dev**3).mean(), (dev**4).mean()
    return {
        "since_launch": total,
        "annual_return": (1 + total) ** (252 / n) - 1,
        "arithmetic_annual": mean * 252,
        "annual_volatility": math.sqrt((dev**2).sum() / (n - 1)) * math.sqrt(252),
        "median_daily": (srt[(n - 1) // 2] + srt[n // 2]) / 2,
        "q05_daily": srt[lo] + (h - lo) * (srt[min(lo + 1, n - 1)] - srt[lo]),
        "skewness": m3 / m2**1.5,
        "excess_kurtosis": m4 / m2**2 - 3,
    }


def summary(s, values, label):
    got = s.call("return_summary", values)
    expect.true(isinstance(got, dict), f"`return_summary({label})` should return a dict, but it returned {short(got)}.")
    missing = [k for k in KEYS if k not in got]
    expect.true(not missing, f"`return_summary({label})` is missing the key(s) {', '.join(repr(k) for k in missing)}.")
    return got


def compare(s, values, label, keys, kind="closed_form"):
    got, ref = summary(s, values, label), reference(values)
    for key in keys:
        expect.close(got[key], ref[key], kind=kind, what=f'return_summary({label})["{key}"]')


@check("Balanced: the total and the compound annual return", concept="stat.annualisation",
       feedback="The compound annual return comes from the first and last values alone: the total growth factor raised "
       "to the power 252 / n, less one, where n is the number of daily returns (one fewer than the number of values).")
def compound(s):
    compare(s, BALANCED, "models['balanced']", ["since_launch", "annual_return"])


@check("Balanced: the arithmetic annual mean and the annual volatility", concept="stat.annualisation",
       feedback="A mean scales with time, so the daily mean is multiplied by 252. A standard deviation scales with the "
       "square root of time, so the daily standard deviation is multiplied by the square root of 252.")
def arithmetic(s):
    compare(s, BALANCED, "models['balanced']", ["arithmetic_annual", "annual_volatility"])


@check("The volatility is a sample standard deviation (ddof=1)", category="numerical", concept="prob.standard_deviation",
       feedback="Divide the squared deviations by n - 1, not n. NumPy's `np.std` divides by n unless you pass `ddof=1`; "
       "pandas' `.std()` already uses ddof=1. On a five-day record the difference is about 12%.")
def ddof(s):
    compare(s, SHORT, "pd.Series([100.0, 101.0, 99.5, 100.2, 102.0, 101.1])", ["annual_volatility"])


@check("The median and the 5th percentile, on Balanced and on five returns", concept="stat.quantiles",
       feedback="The 5th percentile is the q = 0.05 quantile with linear interpolation: sort the returns, find the "
       "position (n - 1) x 0.05 and interpolate between the two neighbouring returns. `np.quantile(r, 0.05)` and "
       "`r.quantile(0.05)` both do this by default. The median of an even number of returns is the average of the "
       "middle two.")
def quantiles(s):
    compare(s, BALANCED, "models['balanced']", ["median_daily", "q05_daily"])
    compare(s, SHORT, "pd.Series([100.0, 101.0, 99.5, 100.2, 102.0, 101.1])", ["median_daily", "q05_daily"])


@check("Skewness and excess kurtosis, as scipy computes them by default", concept="prob.moments",
       feedback="`scipy.stats.skew(r)` and `scipy.stats.kurtosis(r)` with no other arguments: the plain moment "
       "estimators, and kurtosis less 3. pandas' `.skew()` and `.kurt()` apply small-sample corrections and give "
       "different numbers.")
def shape(s):
    compare(s, BALANCED, "models['balanced']", ["skewness", "excess_kurtosis"])


@check("A record of exactly 252 returns: its annual return is its total return", category="edge",
       concept="stat.annualisation",
       feedback="One firm year of returns compounds to exactly one year, so the annual return equals the return since "
       "launch. If they differ, the exponent is counting values rather than returns, or using a calendar other than "
       "252 days.")
def one_year(s):
    values = BALANCED.iloc[100:353]
    got = summary(s, values, "models['balanced'].iloc[100:353]")
    expect.close(got["annual_return"], got["since_launch"], kind="closed_form",
                 what='return_summary(models["balanced"].iloc[100:353])["annual_return"]')
    compare(s, values, "models['balanced'].iloc[100:353]", ["since_launch"])


@check("Steady growth: no volatility, and compounding inside the year", category="edge", concept="stat.annualisation",
       feedback="A portfolio that grows by the same 0.02% every day has no spread at all, and its compound annual return "
       "is 1.0002 to the power 252, less one: slightly more than 252 x 0.0002, because each day's growth earns growth.")
def steady(s):
    values = pd.Series(100 * 1.0002 ** np.arange(400))
    got = summary(s, values, "a Series growing 0.02% a day")
    expect.close(got["annual_volatility"], 0.0, tol=1e-12, what='return_summary(steady)["annual_volatility"]')
    expect.close(got["annual_return"], 1.0002**252 - 1, kind="closed_form", what='return_summary(steady)["annual_return"]')
    expect.close(got["arithmetic_annual"], 0.0002 * 252, kind="closed_form", what='return_summary(steady)["arithmetic_annual"]')


@check("The units of the values do not matter", category="edge", concept="stat.location_spread",
       feedback="Every figure is built from returns, which have no units: the same portfolio valued in thousands, or "
       "indexed by position rather than by date, must give the same summary.")
def units(s):
    plain = summary(s, BALANCED, "models['balanced']")
    scaled = summary(s, pd.Series(BALANCED.to_numpy() * 1000.0), "the balanced values times 1000, without dates")
    for key in KEYS:
        expect.close(scaled[key], plain[key], kind="closed_form",
                     what=f'return_summary(the balanced values times 1000, without dates)["{key}"]')


@check("A dict of exactly the eight keys, holding numbers", category="quality", concept="stat.location_spread",
       feedback="Return a plain dict with exactly the keys in Eleanor's table. Convert each value with `float()` so "
       "that a caller gets a number, not a one-element Series.")
def shape_of_result(s):
    got = summary(s, BALANCED, "models['balanced']")
    extra = [k for k in got if k not in KEYS]
    expect.true(not extra, f"`return_summary` returned key(s) the definitions do not include: {', '.join(repr(k) for k in extra)}.")
    for key in KEYS:
        value = got[key]
        expect.true(isinstance(value, (int, float, np.floating)) and not isinstance(value, bool),
                    f'`return_summary(...)["{key}"]` should be a number, but it is {short(value)}.')


@check("The Series passed in is not changed", category="quality", concept="stat.location_spread",
       feedback="Compute the returns into a new object. Assigning into `values`, or calling a method with "
       "`inplace=True` on it, changes the caller's data.")
def no_mutation(s):
    s.expect_no_mutation("return_summary", BALANCED.copy())
