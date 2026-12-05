import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

_navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
_r = _navs[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change().dropna()
MEAN, COV = _r.mean().to_numpy(), _r.cov().to_numpy()
BALANCED = np.array([0.40, 0.15, 0.35, 0.10])
LOSS = 0.0125
KEYS = {"estimate", "se", "plain_se", "variance_ratio"}
FIELDS = {"exact": "number", "estimate": "number", "se": "number", "variance_ratio": "number",
          "plain_paths_needed": "number", "explanation": "text"}


def exact(weights, mean, cov, loss):
    """Under a multivariate normal the portfolio return is normal: its tail probability in closed form."""
    weights = np.asarray(weights, dtype=float)
    return float(stats.norm.cdf((-loss - weights @ mean) / math.sqrt(weights @ cov @ weights)))


def run(s, weights, mean, cov, loss, n, seed, label):
    got = s.call("tail_probability", weights, mean, cov, loss, n, np.random.default_rng(seed))
    expect.true(isinstance(got, dict) and KEYS <= set(got),
                f"`tail_probability({label})` should return a dict with the keys {sorted(KEYS)}, but it returned {short(got)}.")
    for key in KEYS:
        expect.true(np.isfinite(float(got[key])), f'`tail_probability({label})["{key}"]` is {short(got[key])}, not a number.')
    return got


def accurate_and_efficient(s, weights, mean, cov, loss, n, seed, label):
    p = exact(weights, mean, cov, loss)
    got = run(s, weights, mean, cov, loss, n, seed, label)
    est, se = float(got["estimate"]), float(got["se"])
    expect.true(se > 0, f'`tail_probability({label})["se"]` is {se}: a sampled estimate always has some error.')
    expect.estimate(est, p, se, what=f'tail_probability({label})["estimate"], judged by your own standard error')
    plain = math.sqrt(p * (1 - p) / n)
    expect.true(se <= 1.1 * plain / math.sqrt(10),
                f'`tail_probability({label})["se"]` is {se:.3g}; plain sampling gives {plain:.3g} at this n, so the variance '
                f"ratio is only {(plain / se) ** 2:.1f}. The brief asks for at least 10: the same precision from a tenth of the paths.")
    expect.close(got["plain_se"], math.sqrt(est * (1 - est) / n), kind="closed_form", what=f'tail_probability({label})["plain_se"]')
    expect.close(got["variance_ratio"], (float(got["plain_se"]) / se) ** 2, kind="closed_form",
                 what=f'tail_probability({label})["variance_ratio"]')
    return got


@check("scenarios: the right means and covariances", concept="stat.correlated_sampling",
       feedback="Factor the covariance as L L' with `np.linalg.cholesky`, draw an (n, k) array of independent standard "
       "normals from `rng`, and return mean + z @ L.T: each row then has covariance L L' = cov.")
def scenario_moments(s):
    n = 200_000
    got = np.asarray(s.call("scenarios", MEAN, COV, n, np.random.default_rng(20261225)), dtype=float)
    expect.true(got.shape == (n, 4), f"`scenarios(mean, cov, 200_000, rng)` should have shape (200000, 4), but has {got.shape}.")
    for i in range(4):
        expect.estimate(got[:, i].mean(), MEAN[i], math.sqrt(COV[i, i] / n), what=f"scenarios(...)[:, {i}].mean()")
    sample = np.cov(got, rowvar=False)
    for i, j in ((0, 1), (0, 2), (2, 3)):
        se = math.sqrt((COV[i, j] ** 2 + COV[i, i] * COV[j, j]) / n)
        expect.estimate(sample[i, j], COV[i, j], se, what=f"the sample covariance of columns {i} and {j}")
    port = got @ BALANCED
    var = BALANCED @ COV @ BALANCED
    expect.estimate(port.var(ddof=1), var, var * math.sqrt(2 / (n - 1)), what="the variance of scenarios(...) @ weights")


@check("scenarios draws only from rng, for any number of assets", category="quality", concept="se.reproducibility",
       feedback="Take the number of assets from the mean vector and draw every normal from the `rng` you are given.")
def scenario_rng(s):
    expect.true(not s.uses_global_random(within="scenarios"), "`scenarios` draws from global random state instead of `rng`.")
    s.expect_reproducible("scenarios", MEAN[:2], COV[:2, :2], 50)
    got = np.asarray(s.call("scenarios", MEAN[:2], COV[:2, :2], 10, np.random.default_rng(1)))
    expect.true(got.shape == (10, 2), f"`scenarios` for two assets and 10 paths should have shape (10, 2), but has {got.shape}.")


@check("tail_probability: the balanced sleeve's 1-in-100 loss, a tenth of the work", concept="stat.importance_sampling",
       feedback="Plain sampling cannot reach a variance ratio of 10. Shift the standard normals towards the loss region "
       "(the most likely point of the half-space where the portfolio loses), and weight each draw by the ratio of the "
       "standard normal density to the shifted one, exp(-delta . z + |delta|^2 / 2).")
def balanced(s):
    accurate_and_efficient(s, BALANCED, MEAN, COV, LOSS, 100_000, 20261226, "balanced, mean, cov, 0.0125, 100_000, rng")


@check("The standard error is honest", category="numerical", concept="stat.monte_carlo_design",
       feedback="Across 40 runs with different seeds, the estimates should scatter by about the standard error each run "
       "reports, and average to the exact probability. The standard error of a weighted estimate is the sample "
       "standard deviation of the weighted indicators over sqrt(n), never the plain binomial formula.")
def honest(s):
    p = exact(BALANCED, MEAN, COV, LOSS)
    ests, ses = [], []
    for seed in range(40):
        got = run(s, BALANCED, MEAN, COV, LOSS, 20_000, 20262000 + seed, "balanced, ..., 20_000, rng")
        ests.append(float(got["estimate"]))
        ses.append(float(got["se"]))
    spread, typical = float(np.std(ests, ddof=1)), float(np.mean(ses))
    expect.true(0.55 <= spread / typical <= 1.6,
                f"Over 40 runs of 20,000 paths the estimates scatter by {spread:.3g}, but the reported standard errors average "
                f"{typical:.3g}: the standard error does not describe the estimator's real error.")
    expect.estimate(float(np.mean(ests)), p, spread / math.sqrt(40), what="the average of 40 runs' estimates")


@check("Every draw comes from rng", category="quality", concept="se.reproducibility",
       feedback="Draw from the `rng` you are given, so that one seed reproduces a result and another changes it.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="tail_probability"), "`tail_probability` draws from global random state instead of `rng`.")
    s.expect_reproducible("tail_probability", BALANCED, MEAN, COV, LOSS, 2000)


@check("Nothing passed in is changed", category="quality", concept="stat.correlated_sampling",
       feedback="Convert inputs into new arrays; never overwrite the caller's weights, mean or covariance.")
def no_mutation(s):
    s.expect_no_mutation("scenarios", MEAN.copy(), COV.copy(), 100, np.random.default_rng(2))
    s.expect_no_mutation("tail_probability", list(BALANCED), MEAN.copy(), COV.copy(), LOSS, 1000, np.random.default_rng(3))


@check("FINDINGS: the balanced sleeve", concept="stat.importance_sampling",
       feedback="exact is the normal model's probability in closed form, from the portfolio return's mean w'mu and "
       "standard deviation sqrt(w' Sigma w); the estimate and its standard error come from tail_probability with "
       "100,000 paths and seed 20261215; plain paths needed are p(1 - p) / se^2 with the exact p.")
def findings(s):
    found = s.findings(FIELDS)
    p = exact(BALANCED, MEAN, COV, LOSS)
    expect.close(found["exact"], p, kind="closed_form", what='FINDINGS["exact"]')
    se = float(found["se"])
    expect.true(0 < se <= 1.1 * math.sqrt(p * (1 - p) / 100_000 / 10), f'FINDINGS["se"] is {se:.3g}: too large for a tenth of the work.')
    expect.estimate(found["estimate"], p, se, what='FINDINGS["estimate"]')
    expect.true(float(found["variance_ratio"]) >= 10, f'FINDINGS["variance_ratio"] is {found["variance_ratio"]}: at least 10 is required.')
    expect.close(found["plain_paths_needed"], p * (1 - p) / se**2, rel=1e-6, what='FINDINGS["plain_paths_needed"]')


@check("Hidden check", hidden=True, category="correctness", concept="stat.importance_sampling",
       feedback="A hidden case uses another portfolio, with no bonds to cushion it, and a rarer loss. The shift must be "
       "worked out from the portfolio, the covariance and the loss each time, never fixed for the balanced sleeve.")
def other_portfolio(s):
    growth = np.array([0.60, 0.25, 0.0, 0.15])
    p_loss = 0.03
    expect.true(1e-4 < exact(growth, MEAN, COV, p_loss) < 1e-2, "internal: the hidden loss should be rare")
    accurate_and_efficient(s, growth, MEAN, COV, p_loss, 50_000, 20261227, "another portfolio, a rarer loss")


@check("Hidden check", hidden=True, category="edge", concept="stat.correlated_sampling",
       feedback="A hidden case has three assets, one of them held short, with strongly negative correlations. Nothing in "
       "the method should assume four assets, long positions, or positive correlations.")
def three_assets(s):
    cov = np.array([[0.0004, -0.00018, 0.00005], [-0.00018, 0.0002, -0.00004], [0.00005, -0.00004, 0.0001]])
    mean = np.array([0.0003, 0.0001, 0.0002])
    weights = np.array([0.8, 0.5, -0.3])
    loss = 0.035
    expect.true(1e-5 < exact(weights, mean, cov, loss) < 1e-2, "internal: the hidden loss should be rare")
    accurate_and_efficient(s, weights, mean, cov, loss, 50_000, 20261228, "three assets, one short")
