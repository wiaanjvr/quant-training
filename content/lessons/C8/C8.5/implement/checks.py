import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

_index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
LOG_LEVEL = np.log(_index)
LOG_RETURN = LOG_LEVEL.diff().dropna()

# The true share of |t| > 1.96 for independent Gaussian random walks, from 400,000 simulated pairs per length
# (content/datasets/generators/lesson_files/c8a/c85/spurious_truth.py; Monte Carlo standard error about 0.0007).
TRUE_RATE = {50: 0.6702, 100: 0.7654, 400: 0.8807}


def reference_df(y):
    """Closed form for one regressor: slope = Sxy / Sxx, se = sqrt(RSS / (m - 2) / Sxx)."""
    y = np.asarray(y, float)
    dy, lag = np.diff(y), y[:-1]
    lc, dc = lag - lag.mean(), dy - dy.mean()
    gamma = (lc @ dc) / (lc @ lc)
    resid = dc - gamma * lc
    se = math.sqrt(resid @ resid / (len(dy) - 2) / (lc @ lc))
    return gamma, gamma / se


def reference_acf(x, k):
    x = np.asarray(x, float)
    m = x.mean()
    return sum((x[t] - m) * (x[t - k] - m) for t in range(k, len(x))) / sum((v - m) ** 2 for v in x)


def result(s, y, label):
    got = s.call("dickey_fuller", y)
    expect.true(isinstance(got, dict) and {"gamma", "t", "n"} <= set(got),
                f"`dickey_fuller({label})` should return a dict with the keys 'gamma', 't' and 'n', but it returned {short(got)}.")
    return got


def ar1(seed, n, phi):
    rng = np.random.default_rng(seed)
    x = np.zeros(n)
    for t in range(1, n):
        x[t] = phi * x[t - 1] + rng.standard_normal()
    return x


@check("The index's log level: no evidence against a unit root", concept="qr.stationarity_intro",
       feedback="Regress the change of y on an intercept and y's previous value: m = n - 1 rows, residual variance RSS / "
       "(m - 2), and the t of gamma is its coefficient over its standard error.")
def index_level(s):
    got = result(s, LOG_LEVEL, "log_level")
    gamma, t = reference_df(LOG_LEVEL)
    expect.close(got["gamma"], gamma, kind="numerical", what='dickey_fuller(log_level)["gamma"]')
    expect.close(got["t"], t, kind="numerical", what='dickey_fuller(log_level)["t"]')
    expect.equal(got["n"], len(LOG_LEVEL) - 1, what='dickey_fuller(log_level)["n"]')


@check("The index's log returns, and a series that pulls back", concept="qr.stationarity_intro",
       feedback="The same regression on any series: a stationary one gives a large negative t. Check that the response "
       "is the change from t - 1 to t and the regressor the value at t - 1, not at t.")
def stationary(s):
    got = result(s, LOG_RETURN, "log_return")
    expect.close(got["t"], reference_df(LOG_RETURN)[1], kind="numerical", what='dickey_fuller(log_return)["t"]')
    x = ar1(20261213, 300, 0.5)
    got = result(s, list(x), "a list of 300 values of an AR(1) with phi 0.5")
    gamma, t = reference_df(x)
    expect.close(got["gamma"], gamma, kind="numerical", what='dickey_fuller(ar1_list)["gamma"]')
    expect.close(got["t"], t, kind="numerical", what='dickey_fuller(ar1_list)["t"]')


@check("Too short a series is refused", category="edge", concept="qr.stationarity_intro",
       feedback="The brief asks for ValueError when y has fewer than 10 values.")
def too_short(s):
    expect.raises(ValueError, s.fn("dickey_fuller"), [1.0, 1.1, 1.05, 1.2, 1.15, 1.3, 1.25, 1.4, 1.35])


@check("Autocorrelations of the index", concept="qr.autocorrelation",
       feedback="Centre the whole series on its full-sample mean, sum the products of values lag apart, and divide by the "
       "total sum of squares. pandas' autocorr is a different estimator (each overlapping piece about its own mean) "
       "and differs in the fourth decimal place.")
def index_acf(s):
    for x, k, label in ((LOG_RETURN, 1, "log_return, 1"), (LOG_RETURN, 5, "log_return, 5"), (LOG_LEVEL, 20, "log_level, 20")):
        expect.close(s.call("autocorrelation", x, k), reference_acf(x.to_numpy(), k), kind="numerical",
                     what=f"autocorrelation({label})")


@check("Lags outside the series are refused; lists work", category="edge", concept="qr.autocorrelation",
       feedback="Accept any sequence; raise ValueError for a lag below 1 or at least the series' length.")
def acf_edges(s):
    x = [0.01, -0.02, 0.015, 0.0, -0.005, 0.02, -0.01]
    expect.close(s.call("autocorrelation", x, 6), reference_acf(x, 6), kind="numerical", what="autocorrelation(x, 6)")
    fn = s.fn("autocorrelation")
    expect.raises(ValueError, fn, x, 0)
    expect.raises(ValueError, fn, x, 7)


@check("Nothing passed in is changed", category="quality", concept="qr.autocorrelation",
       feedback="Work on new arrays: `np.array(y, dtype=float)` copies; subtracting the mean in place does not.")
def no_mutation(s):
    s.expect_no_mutation("dickey_fuller", np.array(LOG_LEVEL.to_numpy()))
    s.expect_no_mutation("autocorrelation", np.array(LOG_RETURN.to_numpy()), 3)
    s.expect_no_mutation("autocorrelation", LOG_RETURN.copy(), 2)


@check("The simulation is reproducible from its generator", category="quality", concept="stat.spurious_correlation",
       feedback="Draw every step from the `rng` argument (`rng.standard_normal`), never from `np.random` directly, so that a "
       "seed reproduces the result.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="spurious_rate"),
                "`spurious_rate` draws from numpy's global random state. Use the `rng` it is given.")
    s.expect_reproducible("spurious_rate", 50, 300)


@check("Unrelated walks look related far more than 5% of the time", concept="stat.spurious_correlation",
       feedback="Each pair is two independent cumulative sums of n standard normal steps; regress the first on the second "
       "with an intercept and count |t| > 1.96. The share should rise with n.")
def rates(s):
    for n, trials, seed in ((100, 2000, 20261214), (400, 1000, 20261215)):
        got = s.call("spurious_rate", n, trials, rng=np.random.default_rng(seed))
        p = TRUE_RATE[n]
        se = math.sqrt(p * (1 - p) / trials + 0.0007 ** 2)
        expect.estimate(got, p, se, what=f"spurious_rate({n}, {trials}, rng)")
