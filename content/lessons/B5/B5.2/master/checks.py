import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

_navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
_r = _navs[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change().dropna()
MEAN, COV = _r.mean().to_numpy(), _r.cov().to_numpy()
BALANCED = np.array([0.40, 0.15, 0.35, 0.10])
GROWTH = np.array([0.60, 0.25, 0.0, 0.15])
SPREAD = np.array([1.0, -1.0, 0.0, 0.0])
KEYS = {"estimate", "se", "paths"}
FIELDS = {"t_probability": "number", "se": "number", "paths": "number", "plain_paths_needed": "number",
          "normal_probability": "number", "years_between_t": "number", "years_between_normal": "number",
          "explanation": "text"}


def exact_t(weights, df, loss):
    """Under the multivariate t a portfolio return is a univariate t with the portfolio's mean and a scale of
    sqrt(w' cov w (df - 2) / df): its tail probability in closed form."""
    weights = np.asarray(weights, dtype=float)
    scale = math.sqrt(weights @ COV @ weights * (df - 2) / df)
    return float(stats.t.cdf((-loss - weights @ MEAN) / scale, df))


def exact_normal(weights, loss):
    return float(stats.norm.cdf((-loss - weights @ MEAN) / math.sqrt(weights @ COV @ weights)))


def run(s, weights, df, loss, target, seed, label):
    got = s.call("stress_probability", weights, MEAN, COV, df, loss, target, np.random.default_rng(seed))
    expect.true(isinstance(got, dict) and KEYS <= set(got),
                f"`stress_probability({label})` should return a dict with the keys {sorted(KEYS)}, but it returned {short(got)}.")
    for key in KEYS:
        expect.true(np.isfinite(float(got[key])), f'`stress_probability({label})["{key}"]` is {short(got[key])}, not a number.')
    return got


def designed(s, weights, df, loss, target, seed, label):
    p = exact_t(weights, df, loss)
    got = run(s, weights, df, loss, target, seed, label)
    est, se, paths = float(got["estimate"]), float(got["se"]), float(got["paths"])
    expect.true(0 < se <= target * (1 + 1e-9),
                f'`stress_probability({label})["se"]` is {se:.3g}, but the target was {target:.3g}: the design must keep '
                "adding paths until the standard error is at most the target.")
    expect.estimate(est, p, se, what=f'stress_probability({label})["estimate"], judged by your own standard error')
    budget = p * (1 - p) / target**2 / 10
    expect.true(paths <= budget,
                f'`stress_probability({label})["paths"]` is {paths:,.0f}; plain sampling needs about {10 * budget:,.0f} '
                f"for that standard error, so the budget is a tenth of it, {budget:,.0f}, pilot runs included.")
    return got


@check("t_scenarios: the tails of each asset and of portfolios", concept="stat.correlated_sampling",
       feedback="Draw each day's correlated normals as z @ L.T, draw one W from a chi-squared with df degrees of freedom "
       "for that day, and scale the whole day's normals by sqrt((df - 2) / W). Each asset, and every portfolio of them, "
       "then follows a t with df degrees of freedom; a separate W for each asset gives portfolios thinner tails than that.")
def scenario_tails(s):
    n = 200_000
    got = np.asarray(s.call("t_scenarios", MEAN, COV, 4, n, np.random.default_rng(20261231)), dtype=float)
    expect.true(got.shape == (n, 4), f"`t_scenarios(mean, cov, 4, 200_000, rng)` should have shape (200000, 4), but has {got.shape}.")
    for i in (0, 2):
        unit = np.eye(4)[i]
        cut = 2.5 * math.sqrt(COV[i, i])
        p = exact_t(unit, 4, cut)
        expect.estimate(float((got[:, i] <= -cut).mean()), p, math.sqrt(p * (1 - p) / n),
                        what=f"the share of t_scenarios(...)[:, {i}] at or below 2.5 standard deviations down")
    for weights, label in ((BALANCED, "the balanced sleeve"), (SPREAD, "MWEI less HAEF")):
        cut = 3.0 * math.sqrt(weights @ COV @ weights)
        p = exact_t(weights, 4, cut)
        expect.estimate(float((got @ weights <= -cut).mean()), p, math.sqrt(p * (1 - p) / n),
                        what=f"the share of days {label} loses 3 standard deviations or more")


@check("t_scenarios draws only from rng, for any number of assets and degrees of freedom", category="quality",
       concept="se.reproducibility",
       feedback="Take the number of assets from the mean vector, use the df you are given, and draw everything from `rng`.")
def scenario_rng(s):
    expect.true(not s.uses_global_random(within="t_scenarios"), "`t_scenarios` draws from global random state instead of `rng`.")
    s.expect_reproducible("t_scenarios", MEAN[:2], COV[:2, :2], 6, 50)
    n = 100_000
    got = np.asarray(s.call("t_scenarios", MEAN[:2], COV[:2, :2], 6, n, np.random.default_rng(20262101)), dtype=float)
    expect.true(got.shape == (n, 2), f"`t_scenarios` for two assets should have shape ({n}, 2), but has {got.shape}.")
    cut = 2.5 * math.sqrt(COV[0, 0])
    p = exact_t(np.eye(4)[0], 6, cut)
    expect.estimate(float((got[:, 0] <= -cut).mean()), p, math.sqrt(p * (1 - p) / n),
                    what="the share of t_scenarios(..., 6, ...)[:, 0] at or below 2.5 standard deviations down")


@check("stress_probability: the balanced sleeve's 2% loss, to the target precision", concept="stat.importance_sampling",
       feedback="Under fat tails the loss is reached mainly on days when W is small, so shifting the normals alone gains "
       "only a factor of about five. Shift W as well (draw it from a gamma with a smaller scale and multiply in its "
       "density ratio), size the main run from a pilot, and keep adding paths until the standard error meets the target.")
def balanced(s):
    designed(s, BALANCED, 4, 0.02, 0.00015, 20262102, "balanced, mean, cov, 4, 0.02, 0.00015, rng")


@check("The standard error is honest", category="numerical", concept="stat.monte_carlo_design",
       feedback="Across 30 runs with different seeds, the estimates should scatter by about the standard error each run "
       "reports, and average to the exact probability. Report the standard error of the final weighted values, not of "
       "the pilot, and never the plain binomial formula.")
def honest(s):
    p = exact_t(BALANCED, 4, 0.02)
    ests, ses = [], []
    for seed in range(30):
        got = run(s, BALANCED, 4, 0.02, 0.00015, 20262200 + seed, "balanced, ..., rng")
        ests.append(float(got["estimate"]))
        ses.append(float(got["se"]))
    spread, typical = float(np.std(ests, ddof=1)), float(np.mean(ses))
    expect.true(0.55 <= spread / typical <= 1.6,
                f"Over 30 runs the estimates scatter by {spread:.3g}, but the reported standard errors average {typical:.3g}: "
                "the standard error does not describe the estimator's real error.")
    expect.estimate(float(np.mean(ests)), p, spread / math.sqrt(30), what="the average of 30 runs' estimates")


@check("Every draw comes from rng", category="quality", concept="se.reproducibility",
       feedback="Draw the pilot and the main run from the `rng` you are given, so that one seed reproduces the answer.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="stress_probability"), "`stress_probability` draws from global random state.")
    s.expect_reproducible("stress_probability", BALANCED, MEAN, COV, 4, 0.02, 0.0005)


@check("report.md for Ingrid", category="quality", concept="stat.monte_carlo_design",
       feedback="Write `report.md` from your code with sections headed Method, Results and Limitations, and state the t "
       "model's probability, its standard error, the paths used and the normal model's probability, each written from the "
       "computed value, and give each section at least 30 words.")
def report(s):
    found = s.findings(FIELDS)
    s.report(["Method", "Results", "Limitations"], min_words=30)
    s.expect_figures_reported({"the t model's probability": found["t_probability"], "its standard error": found["se"],
                               "the paths used": found["paths"], "the normal model's probability": found["normal_probability"]},
                              rel=0.005)


@check("FINDINGS: fat tails against the normal", concept="stat.importance_sampling",
       feedback="Use stress_probability for the balanced sleeve with 4 degrees of freedom, a loss of 0.02, a target of "
       "0.00015 and seed 20261230. The normal model's probability is in closed form; years between losses are "
       "1 / (252 p); plain paths needed are p(1 - p) / se^2 with your estimate.")
def findings(s):
    found = s.findings(FIELDS)
    p = exact_t(BALANCED, 4, 0.02)
    est, se = float(found["t_probability"]), float(found["se"])
    expect.true(0 < se <= 0.00015 * (1 + 1e-9), f'FINDINGS["se"] is {se}; the target was 0.00015.')
    expect.estimate(est, p, se, what='FINDINGS["t_probability"]')
    expect.true(float(found["paths"]) <= p * (1 - p) / 0.00015**2 / 10, f'FINDINGS["paths"] is {found["paths"]}: over a tenth of the plain cost.')
    expect.close(found["plain_paths_needed"], est * (1 - est) / se**2, rel=1e-6, what='FINDINGS["plain_paths_needed"]')
    pn = exact_normal(BALANCED, 0.02)
    expect.close(found["normal_probability"], pn, kind="closed_form", what='FINDINGS["normal_probability"]')
    expect.close(found["years_between_t"], 1 / (252 * est), rel=1e-6, what='FINDINGS["years_between_t"]')
    expect.close(found["years_between_normal"], 1 / (252 * pn), rel=1e-6, what='FINDINGS["years_between_normal"]')


@check("Hidden check", hidden=True, category="correctness", concept="stat.importance_sampling",
       feedback="A hidden case uses another portfolio, other degrees of freedom and another loss. The design must be "
       "worked out from the inputs each time, and still meet the target within a tenth of the plain cost.")
def other(s):
    designed(s, GROWTH, 6, 0.03, 0.0001, 20262103, "another portfolio, df 6, a 3% loss")


@check("Hidden check", hidden=True, category="edge", concept="stat.monte_carlo_design",
       feedback="A hidden case has many degrees of freedom, nearly normal tails, and a rarer loss: the mixing variable "
       "hardly matters there, and the design must still adapt rather than assume fat tails.")
def near_normal(s):
    designed(s, BALANCED, 30, 0.018, 0.00004, 20262104, "df 30, a rarer loss")
