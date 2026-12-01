import math

import numpy as np

from qcheck import check, expect, short

MODEL = {"w_equity": 0.6, "mu_e": 0.07, "sd_e": 0.17, "mu_b": 0.035, "sd_b": 0.06, "rho": 0.2, "df": None}
# Research's case from 4,000,000 paths (the author's reference): success, its own standard error, the poor-start and
# good-start success rates, and the mean and standard deviation of ending wealth in today's money.
P, P_SE = 0.8485765, 0.000179
POOR, GOOD = 0.593709, 0.933532
REAL_MEAN, REAL_SD = 2492379.33, 2848735.07
N = 100_000
_RUNS = {}


def base_run(s, seed):
    """The player's own Part 1 functions, run once per seed and shared between checks."""
    if seed not in _RUNS:
        r = s.call("draw_returns", MODEL, 30, N, rng=np.random.default_rng(seed))
        path, ok = s.call("simulate_paths", 3_000_000, 100_000, 30, 0.025, r)
        _RUNS[seed] = (np.asarray(r, dtype=float), np.asarray(path, dtype=float), np.asarray(ok, dtype=bool))
    return _RUNS[seed]


def ref_start(success, returns, k):
    growth = np.prod(1 + returns[:, :k], axis=1)
    poor = growth <= np.quantile(growth, 0.25)
    return {"poor_start": success[poor].mean(), "good_start": success[~poor].mean(), "poor_share": poor.mean()}


@check("success_rate: the share and its standard error", concept="prob.monte_carlo_error",
       feedback="The rate is the mean of the 0-or-1 successes; its standard error is sqrt(p(1 - p) / n), with n the "
       "number of paths.")
def rate(s):
    got = s.call("success_rate", np.array([True, True, False, True, True, False, True, True]))
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`success_rate(success)` should be a tuple (rate, standard_error), but it is {short(got)}.")
    expect.close(got[0], 0.75, kind="closed_form", what="success_rate(success)[0]")
    expect.close(got[1], math.sqrt(0.75 * 0.25 / 8), kind="closed_form", what="success_rate(success)[1]")


@check("Every path succeeding has a standard error of 0", category="edge", concept="prob.monte_carlo_error",
       feedback="When every path succeeds the estimate is 1 and the formula gives 0. That is a statement about the "
       "simulation, not a guarantee about the family: say so if it ever happens.")
def all_good(s):
    got = s.call("success_rate", [True] * 50)
    expect.close(got[0], 1.0, kind="closed_form", what="success_rate([True] * 50)[0]")
    expect.close(got[1], 0.0, tol=1e-15, what="success_rate([True] * 50)[1]")


@check("ending_wealth: the final column in today's money", concept="prob.when_averages_fail",
       feedback="Take the last column, divide by (1 + inflation) to the power of the number of years (columns less one), "
       "then the mean, the median and the 10% and 90% quantiles with `np.quantile`.")
def ending(s):
    rng = np.random.default_rng(20261202)
    path = np.column_stack([np.full(500, 100.0), rng.lognormal(4.0, 1.0, (500, 30))])
    real = path[:, -1] / 1.025**30
    want = {"mean": real.mean(), "median": np.median(real), "p10": np.quantile(real, 0.10), "p90": np.quantile(real, 0.90)}
    got = s.call("ending_wealth", path, 0.025)
    expect.true(isinstance(got, dict) and set(got) == set(want), f"`ending_wealth(path, 0.025)` should be a dict with the keys {sorted(want)}, but it is {short(got)}.")
    for key, value in want.items():
        expect.close(got[key], float(value), kind="closed_form", what=f'ending_wealth(path, 0.025)["{key}"]')


@check("start_and_success: the odds after a poor start and after any other", concept="prob.conditional",
       feedback="Compute each path's growth factor over its first years, the product of (1 + return). The poor starts are "
       "the paths at or below its 25% quantile; condition on them, and on the rest, by taking the success rate within "
       "each group.")
def start(s):
    rng = np.random.default_rng(20261203)
    returns = rng.normal(0.05, 0.12, (400, 10))
    success = rng.random(400) < 0.4 + 0.5 * (np.prod(1 + returns[:, :5], axis=1) > 1.2)
    want = ref_start(success, returns, 5)
    got = s.call("start_and_success", success, returns, 5)
    expect.true(isinstance(got, dict) and set(got) == set(want), f"`start_and_success(success, returns, 5)` should be a dict with the keys {sorted(want)}, but it is {short(got)}.")
    for key, value in want.items():
        expect.close(got[key], float(value), kind="closed_form", what=f'start_and_success(success, returns, 5)["{key}"]')


@check("The plan's odds: about 85%", category="numerical", concept="prob.simulation",
       feedback="With research's model, 100,000 paths should give odds of about 84.9% with a standard error of about "
       "0.11 points. A gap of several standard errors means a rule of the briefing is not followed in `draw_returns` or "
       "`simulate_paths`.")
def odds(s):
    _, _, ok = base_run(s, 20261204)
    got = s.call("success_rate", ok)
    expect.estimate(got[0], P, math.sqrt(P * (1 - P) / N + P_SE**2), what="success_rate of 100,000 paths")


@check("A poor start: about 59%, against 93%", category="numerical", concept="prob.conditional",
       feedback="Over 100,000 paths the success rate after a poor first five years should be about 59% and after any other "
       "start about 93%. Condition on the first five years' growth of the portfolio, not on the whole path's.")
def sequence(s):
    returns, _, ok = base_run(s, 20261205)
    got = s.call("start_and_success", ok, returns, 5)
    # The poor group holds a quarter of the paths; the sample quantile that defines it adds a little noise, allowed for
    # by a 10% wider standard error (checked over 1,000 seeds).
    expect.estimate(got["poor_start"], POOR, 1.1 * math.sqrt(POOR * (1 - POOR) / (N / 4)), what='start_and_success(...)["poor_start"]')
    expect.estimate(got["good_start"], GOOD, 1.1 * math.sqrt(GOOD * (1 - GOOD) / (0.75 * N)), what='start_and_success(...)["good_start"]')


@check("Hidden check", hidden=True, category="numerical", concept="prob.when_averages_fail",
       feedback="A hidden case checks the mean ending wealth of the plan in today's money, about GBP 2.49 million, which "
       "should agree with the simulation within its own standard error. Divide by inflation over all 30 years.")
def mean_wealth(s):
    _, path, _ = base_run(s, 20261206)
    got = s.call("ending_wealth", path, 0.025)
    expect.estimate(got["mean"], REAL_MEAN, REAL_SD / math.sqrt(N), what='ending_wealth(path, 0.025)["mean"]')


@check("Hidden check", hidden=True, category="edge", concept="prob.conditional",
       feedback="A hidden case uses another length of start and another inflation rate and horizon. Use `first_years`, "
       "`inflation` and the shape of the arrays you are given rather than five years, 2.5% or 30 columns.")
def other(s):
    rng = np.random.default_rng(20261207)
    returns = rng.normal(0.03, 0.2, (300, 12))
    success = rng.random(300) < 0.7
    want = ref_start(success, returns, 10)
    got = s.call("start_and_success", success, returns, 10)
    for key, value in want.items():
        expect.close(got[key], float(value), kind="closed_form", what=f"ten-year start, {key}")
    path = np.column_stack([np.full(300, 50.0), rng.lognormal(3.0, 0.5, (300, 12))])
    got = s.call("ending_wealth", path, 0.04)
    expect.close(got["median"], float(np.median(path[:, -1] / 1.04**12)), kind="closed_form", what="twelve years at 4%, median")
