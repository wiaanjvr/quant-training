import math

import numpy as np
import pandas as pd
from scipy import signal, stats

from qcheck import check, expect, short

BUY = pd.read_csv("buy_list.csv")
FEES = pd.read_csv("managers.csv").set_index("manager")["fee"]
KEYS = {"alpha", "alpha_se", "t", "p", "beta", "residual_vol", "months"}
# Halberd, blocks of 6, 5,000 resamples, level 0.90: means of 200 runs and the spread of one run (the author's reference).
INTERVAL = ((-0.05277, 0.00068), (0.03370, 0.00081))


def record(name):
    g = BUY[BUY["manager"] == name]
    return g["fund_return"].to_numpy(), g["benchmark_return"].to_numpy()


def reference(y, x, lags):
    """Observation by observation, with explicit outer products."""
    n = len(y)
    X = np.column_stack([np.ones(n), x])
    q, r = np.linalg.qr(X)
    coef = np.linalg.solve(r, q.T @ y)
    e = y - X @ coef
    S = sum(e[t] ** 2 * np.outer(X[t], X[t]) for t in range(n))
    for lag in range(1, lags + 1):
        for t in range(lag, n):
            S = S + (1 - lag / (lags + 1)) * e[t] * e[t - lag] * (np.outer(X[t], X[t - lag]) + np.outer(X[t - lag], X[t]))
    r_inv = np.linalg.inv(r)
    bread = r_inv @ r_inv.T
    se = math.sqrt((bread @ S @ bread)[0, 0])
    return {"alpha": 12 * coef[0], "alpha_se": 12 * se, "t": coef[0] / se, "p": 2 * stats.t.sf(abs(coef[0] / se), n - 2),
            "beta": coef[1], "residual_vol": math.sqrt(e @ e / (n - 2) * 12), "months": n}


def years_reference(edge, te, power=0.8, level=0.05):
    return ((stats.norm.ppf(1 - level / 2) + stats.norm.ppf(power)) * te / edge) ** 2


def one_sided(edge, tracking_error, power=0.8, level=0.05):
    return ((stats.norm.ppf(1 - level) + stats.norm.ppf(power)) * tracking_error / edge) ** 2


def no_square(edge, tracking_error, power=0.8, level=0.05):
    return (stats.norm.ppf(1 - level / 2) + stats.norm.ppf(power)) * tracking_error / edge


def agree(s, y, x, lags, label):
    got = s.call("manager_regression", y, x, lags)
    expect.true(isinstance(got, dict) and KEYS <= set(got), f"`manager_regression({label})` should return a dict with the keys {sorted(KEYS)}, but it returned {short(got)}.")
    want = reference(y, x, lags)
    for key in sorted(KEYS):
        expect.close(got[key], want[key], kind="numerical", what=f'manager_regression({label})["{key}"]')


def interval(s, y, x, block, n_boot, level, seed, label):
    got = s.call("alpha_interval", y, x, block, n_boot, level, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, (tuple, list)) and len(got) == 2, f"`alpha_interval({label})` should return (low, high), but it returned {short(got)}.")
    return float(got[0]), float(got[1])


@check("Halberd's regression, as the briefing fixes it", concept="stat.autocorrelated_errors",
       feedback="Regress the fund on the benchmark with an intercept; the standard error is Newey-West with the lags given, "
       "Bartlett weights and no small-sample factor; annualise the intercept and its standard error by 12; the p-value is "
       "two-sided on n - 2 degrees of freedom.")
def halberd(s):
    agree(s, *record("Halberd Active Equity"), 3, "halberd, 3")


@check("Twenty years of Greenshank, and no lags", category="edge", concept="stat.heteroscedasticity",
       feedback="The same calculation for any record length; with `lags` 0 the standard error is White's.")
def greenshank(s):
    y, x = record("Greenshank Equity Income")
    agree(s, y, x, 3, "greenshank, 3")
    agree(s, y, x, 0, "greenshank, 0")


@check("alpha_interval reproduces from rng", concept="se.reproducibility",
       feedback="Draw the block starts only from the `rng` you are given: the same seed must give the same interval.")
def reproducible(s):
    y, x = record("Halberd Active Equity")
    a = interval(s, y, x, 6, 500, 0.9, 11, "halberd, 6, 500, 0.9, rng")
    expect.true(a == interval(s, y, x, 6, 500, 0.9, 11, "the same seed"), "The same seed gave a different interval.")
    expect.true(a != interval(s, y, x, 6, 500, 0.9, 12, "another seed"), "Another seed gave the same interval: is `rng` used?")
    expect.true(not s.uses_global_random(), "Your code draws from global random state somewhere instead of from `rng`.")


@check("Halberd's 90% interval for alpha", category="numerical", concept="stat.block_bootstrap",
       feedback="Circular blocks of 6 months, the fund's and the benchmark's returns resampled together, the intercept of "
       "each resample times 12, and the 5% and 95% quantiles: about -0.053 and 0.034.")
def halberd_interval(s):
    low, high = interval(s, *record("Halberd Active Equity"), 6, 5_000, 0.90, 20261411, "halberd, 6, 5000, 0.9, rng")
    expect.estimate(low, INTERVAL[0][0], INTERVAL[0][1] * 1.02, what="alpha_interval(halberd, ...)[0]")
    expect.estimate(high, INTERVAL[1][0], INTERVAL[1][1] * 1.02, what="alpha_interval(halberd, ...)[1]")


@check("years_needed", concept="stat.power",
       feedback="Square the sum of the two normal quantiles, z at 1 - level / 2 and z at the power, times the tracking error "
       "over the edge. Halberd needs about 74 years.")
def years(s):
    for args in ((0.014, 0.04302), (0.01, 0.05, 0.9, 0.01), (0.02, 0.03, 0.5, 0.10)):
        expect.close(s.call("years_needed", *args), years_reference(*args), kind="closed_form", what=f"years_needed{args}")


@check("Your tests pass on a correct years_needed", concept="se.unit_tests",
       feedback="Each test's assertions must hold for a correct implementation; work the expected values out by hand.")
def tests_sound(s):
    tests = s.tests()
    expect.true(len(tests) >= 2, f"Write at least two `test_` functions; I found {len(tests)}.")
    failed = [(name, message) for name, ok, message in s.run_tests({"years_needed": years_reference}) if not ok]
    expect.true(not failed, f"`{failed[0][0]}` fails against a correct `years_needed` ({failed[0][1]})." if failed else "")


@check("Your tests catch a one-sided level", concept="se.unit_tests",
       feedback="Assert on a value worked out with the two-sided quantile at 1 - level / 2, so that a version using "
       "1 - level gives a different answer.")
def catches_one_sided(s):
    s.expect_tests_catch("years_needed", one_sided, "uses the one-sided quantile 1 - level")


@check("Your tests catch a missing square", concept="se.unit_tests",
       feedback="Assert on an exact value, or on how the years scale with the edge: halving the edge quadruples them.")
def catches_square(s):
    s.expect_tests_catch("years_needed", no_square, "forgets to square")


@check("Hidden check", hidden=True, category="correctness", concept="stat.block_bootstrap",
       feedback="A hidden case uses a fund that is an exact straight line in its benchmark, so every resample must give the "
       "same alpha. Your interval had width: the fund's and the benchmark's months were not resampled together.")
def paired(s):
    rng = np.random.default_rng(20261412)
    x = rng.normal(0.007, 0.045, 60)
    low, high = interval(s, 0.002 + 1.3 * x, x, 6, 400, 0.9, 20261413, "an exact line, 6, 400, 0.9, rng")
    expect.true(abs(low - 0.024) < 1e-9 and abs(high - 0.024) < 1e-9, f"The interval was ({low:.5f}, {high:.5f}); every resample's alpha is 0.024.")


@check("Hidden check", hidden=True, category="numerical", concept="stat.autocorrelated_errors",
       feedback="A hidden case has a manager whose residuals are strongly autocorrelated, with six lags. Your standard error "
       "differs from Newey-West's: check the weights 1 - l / (L + 1) and that each lag adds both orders of every pair.")
def dependent(s):
    rng = np.random.default_rng(20261414)
    x = rng.normal(0.007, 0.045, 120)
    e = signal.lfilter([1.0], [1.0, -0.6], rng.normal(0, 0.012, 140))[20:]
    agree(s, 0.001 + 0.9 * x + e, x, 6, "an autocorrelated manager, 6")
