import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

_levels = pd.read_csv("index.csv")["level"].to_numpy()
POP = _levels[1:] / _levels[:-1] - 1
MU = float(POP.mean())
SIGMA = float(POP.std())                                  # the population's own sd: ddof=0
KURT = float(((POP - MU) ** 4).mean() / SIGMA**4 - 3)     # its excess kurtosis
TRIALS = 20_000


def mean_of_rows(x):
    return x.mean(axis=1)


def estimates(s, statistic, n, trials, seed, label):
    got = s.call("sampling_distribution", POP, statistic, n, trials, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, np.ndarray), f"`sampling_distribution(returns, {label}, {n}, {trials}, rng)` should return a "
                f"NumPy array, but it returned {short(got)}.")
    expect.true(got.shape == (trials,), f"`sampling_distribution(returns, {label}, {n}, {trials}, rng)` should hold {trials} "
                f"estimates, one per sample, but its shape is {got.shape}.")
    return got


@check("One estimate per sample, from samples shaped (trials, n)", concept="stat.sampling_distribution",
       feedback="Draw every sample at once as a (trials, n) array, one sample per row, and hand the whole array to "
       "`statistic`, which returns one estimate per row.")
def shape(s):
    estimates(s, mean_of_rows, 21, 500, 20261202, "mean of rows")
    sizes = estimates(s, lambda x: np.full(x.shape[0], float(x.shape[1])), 21, 300, 20261202, "row length")
    expect.true(np.all(sizes == 21), "`statistic` should receive samples of n values per row; it received rows of "
                f"length {sizes[0]:g}.")


@check("Every draw comes from the population, with replacement", category="edge", concept="stat.sampling_distribution",
       feedback="Draw values from `population` itself with replacement (`rng.choice(population, size=...)`), so that a "
       "sample can be larger than the population and every value in it is one of the population's.")
def from_population(s):
    first = estimates(s, lambda x: x[:, 0], 21, 400, 20261203, "first value of each sample")
    expect.true(np.isin(first, POP).all(), "Some drawn values are not members of the population.")
    tiny = np.array([0.01, -0.02, 0.03])
    got = s.call("sampling_distribution", tiny, lambda x: x.max(axis=1), 10, 50, rng=np.random.default_rng(5))
    expect.true(np.shape(got) == (50,) and np.isin(got, tiny).all(),
                "`sampling_distribution([0.01, -0.02, 0.03], max of rows, 10, 50, rng)` should work: samples of 10 "
                "drawn with replacement from three values.")


@check("The same seed reproduces the estimates, and nothing comes from global random state",
       concept="prob.simulation",
       feedback="Draw only from the `rng` argument. `np.random.choice` and `random.choice` use hidden global state.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="sampling_distribution"),
                "`sampling_distribution` draws from global random state instead of `rng`.")
    s.expect_reproducible("sampling_distribution", POP, mean_of_rows, 21, 200)


@check("Sample means of 21 days are centred on the population mean", category="numerical", concept="stat.estimators",
       feedback="The sample mean is an unbiased estimator: averaged over many samples it lands on the population mean. "
       "If yours does not, the samples are not being drawn uniformly from the population.")
def centred(s):
    means = estimates(s, mean_of_rows, 21, TRIALS, 20261204, "mean of rows")
    expect.estimate(means.mean(), MU, SIGMA / math.sqrt(21 * TRIALS), what="sampling_distribution(...).mean()")


@check("Their scatter is the standard error, sigma / sqrt(21)", category="numerical", concept="prob.standard_error",
       feedback="The standard deviation of the sample means should be the population's sigma divided by the square root "
       "of the sample size. Too small a scatter usually means the samples overlap or were not drawn with replacement.")
def scatter(s):
    means = estimates(s, mean_of_rows, 21, TRIALS, 20261205, "mean of rows")
    se = SIGMA / math.sqrt(21)
    kurt_mean = KURT / 21
    expect.estimate(means.std(ddof=1), se, se * math.sqrt((2 + kurt_mean) / (4 * TRIALS)),
                    what="sampling_distribution(...).std(ddof=1)")


@check("estimator_report: bias, standard error and RMSE", concept="stat.estimators",
       feedback="Bias is the average estimate minus the truth; the standard error is the sample standard deviation of "
       "the estimates (ddof=1); the RMSE is the square root of the average of (estimate - truth) squared.")
def report(s):
    got = s.call("estimator_report", np.array([0.1, 0.3, 0.2, 0.4]), 0.2)
    expect.true(isinstance(got, dict) and {"bias", "standard_error", "rmse"} <= set(got),
                f"`estimator_report(...)` should return a dict with bias, standard_error and rmse, but it returned {short(got)}.")
    expect.close(got["bias"], 0.05, kind="closed_form", what='estimator_report([0.1, 0.3, 0.2, 0.4], 0.2)["bias"]')
    expect.close(got["standard_error"], math.sqrt(0.05 / 3), kind="closed_form",
                 what='estimator_report([0.1, 0.3, 0.2, 0.4], 0.2)["standard_error"]')
    expect.close(got["rmse"], math.sqrt(0.015), kind="closed_form", what='estimator_report([0.1, 0.3, 0.2, 0.4], 0.2)["rmse"]')


@check("estimator_report accepts a list, and a perfect estimator has no error", category="edge", concept="stat.estimators",
       feedback="Convert `estimates` with `np.asarray(estimates, dtype=float)` so that a list works. An estimator that "
       "always returns the truth has zero bias, zero standard error and zero RMSE.")
def perfect(s):
    got = s.call("estimator_report", [0.07, 0.07, 0.07], 0.07)
    for key in ("bias", "standard_error", "rmse"):
        expect.close(got[key], 0.0, tol=1e-15, what=f'estimator_report([0.07, 0.07, 0.07], 0.07)["{key}"]')


@check("RMSE squared is bias squared plus the spread", category="numerical", concept="stat.estimators",
       feedback="The mean squared error splits into bias squared plus the variance of the estimates around their own "
       "mean. If your three numbers do not satisfy that, one of them is measured from the wrong centre.")
def decomposition(s):
    e = np.random.default_rng(20261206).normal(0.03, 0.01, 1000)
    got = s.call("estimator_report", e, 0.025)
    expect.close(got["rmse"] ** 2, got["bias"] ** 2 + got["standard_error"] ** 2 * 999 / 1000, kind="closed_form",
                 what="rmse ** 2 against bias ** 2 + standard_error ** 2 x (n - 1) / n")
