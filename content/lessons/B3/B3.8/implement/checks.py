import math

import numpy as np

from advisers_model import simulate_success
from qcheck import check, expect, short


def se(p, n):
    return math.sqrt(p * (1 - p) / n)


@check("success_rate: the share of True", concept="prob.lln",
       feedback="A success rate is the mean of 0-or-1 indicators: the number of successful paths over the number of "
       "paths. It must work for booleans and for 0s and 1s, in a list or an array.")
def rate(s):
    expect.close(s.call("success_rate", [True, False, True, True]), 0.75, kind="closed_form", what="success_rate([True, False, True, True])")
    expect.close(s.call("success_rate", np.array([1, 0, 0, 0, 0])), 0.2, kind="closed_form", what="success_rate(np.array([1, 0, 0, 0, 0]))")


@check("standard_error(0.81, 400) is 0.0196", concept="prob.monte_carlo_error",
       feedback="Each path is an indicator with variance p(1 - p); the average of n independent ones has variance "
       "p(1 - p) / n. Take the square root, and divide by n inside it, not outside.")
def standard(s):
    expect.close(s.call("standard_error", 0.81, 400), se(0.81, 400), kind="closed_form", what="standard_error(0.81, 400)")
    expect.close(s.call("standard_error", 0.5, 10_000), 0.005, kind="closed_form", what="standard_error(0.5, 10_000)")


@check("Certain outcomes, and inputs that make no sense", category="edge", concept="prob.monte_carlo_error",
       feedback="A rate of 0 or 1 has no spread between paths, so its standard error is 0, which is a warning about the "
       "estimate rather than a reassurance. A rate outside 0 to 1, or fewer than one path, is an error: raise ValueError.")
def edges(s):
    expect.close(s.call("standard_error", 1.0, 400), 0.0, tol=1e-15, what="standard_error(1.0, 400)")
    f = s.fn("standard_error")
    expect.raises(ValueError, f, 1.2, 400, what="standard_error(1.2, 400)")
    expect.raises(ValueError, f, 0.8, 0, what="standard_error(0.8, 0)")


@check("Camille's runs are 1.91 standard errors apart", concept="prob.monte_carlo_error",
       feedback="Two independent runs: the variance of their difference is the sum of their variances, so its standard "
       "error is sqrt(se_1^2 + se_2^2). Adding the two standard errors themselves overstates it.")
def apart(s):
    want = 0.05 / math.sqrt(se(0.81, 400) ** 2 + se(0.86, 400) ** 2)
    expect.close(s.call("runs_apart", 0.81, 400, 0.86, 400), want, kind="closed_form", what="runs_apart(0.81, 400, 0.86, 400)")
    expect.close(s.call("runs_apart", 0.86, 400, 0.81, 400), want, kind="closed_form", what="runs_apart(0.86, 400, 0.81, 400)")
    expect.close(s.call("runs_apart", 0.8, 100, 0.8, 900), 0.0, tol=1e-15, what="runs_apart(0.8, 100, 0.8, 900)")


@check("paths_needed: the smallest n that meets the target", concept="prob.monte_carlo_error",
       feedback="Solve sqrt(p(1 - p) / n) <= target for n: n >= p(1 - p) / target^2, rounded up to a whole path. The "
       "answer must meet the target, and one path fewer must not.")
def needed(s):
    for p, t in ((0.8346, 0.005), (0.5, 0.0099), (0.97, 0.0021), (0.81, 0.0196)):
        n = s.call("paths_needed", p, t)
        expect.true(isinstance(n, (int, np.integer)), f"`paths_needed({p}, {t})` should be a whole number, but it is {short(n)}.")
        expect.true(se(p, n) <= t and (n == 1 or se(p, n - 1) > t),
                    f"`paths_needed({p}, {t})` gave {n}, but the smallest number of paths with a standard error of at most "
                    f"{t} is {math.ceil(p * (1 - p) / t ** 2 - 1e-9)}.")


@check("running_rate: the rate after every path", concept="prob.lln",
       feedback="Divide the running count of successes after k paths by k, for k = 1 to n: `np.cumsum` gives the "
       "running counts. The last value is the overall rate.")
def running(s):
    got = s.call("running_rate", [True, False, False, True, True])
    expect.seq_close(list(np.asarray(got, dtype=float)), [1.0, 0.5, 1 / 3, 0.5, 0.6], tol=1e-12, what="running_rate([True, False, False, True, True])")


@check("estimate runs the model once and reproduces from its rng", concept="prob.simulation",
       feedback="Call `simulate_success(n, rng)` once, with the `rng` you were given, and summarise the result. Drawing "
       "from global random state, or making a new generator inside, ignores the caller's seed.")
def estimates(s):
    got = s.call("estimate", 2_000, np.random.default_rng(20261203))
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`estimate(2_000, rng)` should be a tuple (rate, standard_error), but it is {short(got)}.")
    p = float(simulate_success(2_000, np.random.default_rng(20261203)).mean())
    expect.close(got[0], p, kind="closed_form", what="estimate(2_000, rng)[0]")
    expect.close(got[1], se(p, 2_000), kind="closed_form", what="estimate(2_000, rng)[1]")
    expect.true(not s.uses_global_random(within="estimate"), "`estimate` draws from global random state instead of `rng`.")
    s.expect_reproducible("estimate", 500)
