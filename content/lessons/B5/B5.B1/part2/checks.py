import math

import numpy as np
import pandas as pd
from scipy import optimize, stats

from qcheck import check, expect, short

NAMES = ("Financials", "Technology", "Energy", "Real Estate", "Utilities")
W = np.array([0.25, 0.25, 0.20, 0.15, 0.15])
_p = pd.read_csv("prices.csv", parse_dates=["date"])
_sec = pd.read_csv("securities.csv").set_index("ticker")["sector"]
_r = _p.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
SLEEVES = pd.DataFrame({n: _r[_sec.index[_sec == n]].mean(axis=1) for n in NAMES})
X = SLEEVES.to_numpy()
FIELDS = {"nu": "number", "var99": "number", "es99": "number", "var99_se": "number", "es99_se": "number",
          "var99_gaussian": "number", "var99_historical": "number", "p_loss_5pct": "number", "p_loss_5pct_se": "number",
          "efficiency": "number", "model_note": "text"}
# The committee's model at 200,000 draws: mean and spread over 400 seeds, and the Gaussian copula's over 320
# (b5_b1_figures.py, check_references; 20 seeds had left the Gaussian figure 0.23 of a spread too high).
VAR_200K, VAR_SD = 0.024426, 1.54e-4
ES_200K, ES_SD = 0.032918, 3.46e-4
GAUSS_VAR_200K, GAUSS_VAR_SD = 0.023619, 1.29e-4
# Importance sampling: 1,600 runs of 200,000 draws at a 5% loss and 1,100 at 4% (check_references). The weights are
# heavy-tailed, and the earlier values from 12 million draws sat several of these standard errors low.
P5, P5_SE = 0.0005880, 5.2e-7
P4, P4_SE = 0.0014421, 1.0e-6
# A reported importance-sampling standard error is itself noisy: one large weight can inflate it. With the hint's
# design (a shift of 1.5 to 2 on the normals) a single run reports less than four times plain sampling's efficiency
# on 1.5% to 7% of seeds although its true efficiency is 6.5 to 8. The checks therefore judge the median of several
# runs' standard errors, and allow 20% for the noise in it (half of plain sampling's error becomes 1 / 1.8 of it).
EFFICIENCY_SEEDS = (20261295, 20261297, 20261298, 20261299, 20261300)


def nll(xi, sigma, y):
    if sigma <= 0 or np.any(1 + xi * y / sigma <= 0):
        return np.inf
    return len(y) * np.log(sigma) + (1 + 1 / xi) * np.log1p(xi * y / sigma).sum()


def tail_fit(returns):
    losses = -np.asarray(returns, dtype=float)
    u = np.quantile(losses, 0.9)
    y = losses[losses > u] - u
    c, _, sc = stats.genpareto.fit(y, floc=0)
    r = optimize.minimize(lambda p: nll(p[0], p[1], y), [c, sc], method="Nelder-Mead", options={"xatol": 1e-12, "fatol": 1e-12, "maxiter": 20000})
    return {"threshold": u, "xi": r.x[0], "sigma": r.x[1], "se_xi": float("nan"), "n_exceed": len(y), "n": len(losses),
            "loglik": -r.fun, "loglik_exponential": -len(y) * np.log(y.mean()) - len(y)}


def kendall(x):
    d = x.shape[1]
    R = np.eye(d)
    for i in range(d):
        for j in range(i + 1, d):
            R[i, j] = R[j, i] = math.sin(math.pi / 2 * stats.kendalltau(x[:, i], x[:, j])[0])
    w, V = np.linalg.eigh(R)
    if w.min() < 1e-8:
        B = V @ np.diag(np.maximum(w, 1e-8)) @ V.T
        dd = np.sqrt(np.diag(B))
        R = B / np.outer(dd, dd)
    return R


def nu_fit(x, R):
    u = np.column_stack([stats.rankdata(x[:, j]) for j in range(x.shape[1])]) / (len(x) + 1)
    f = lambda v: -np.sum(stats.multivariate_t(loc=np.zeros(x.shape[1]), shape=R, df=v).logpdf(stats.t.ppf(u, v)) - stats.t.logpdf(stats.t.ppf(u, v), v).sum(axis=1))
    grid = np.geomspace(2, 200, 80)
    k = int(np.argmin([f(v) for v in grid]))
    return optimize.minimize_scalar(f, bounds=(grid[max(k - 1, 0)], grid[min(k + 1, 79)]), method="bounded", options={"xatol": 1e-10}).x


FITS = [tail_fit(X[:, j]) for j in range(5)]
R = kendall(X)
DEP = {"corr": R, "nu": nu_fit(X, R)}


def book_of(s, n, seed):
    got = s.call("simulate_book", X, FITS, DEP, W, n, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, np.ndarray) and got.shape == (n,), f"`simulate_book(..., {n}, rng)` should return {n} book returns, but it returned {short(got)}.")
    return got


@check("The dependence: Kendall correlations and nu by maximum likelihood", concept="stat.copulas",
       feedback="sin(pi tau / 2) for every pair of sleeves, then nu maximising the t copula log-likelihood of the "
       "pseudo-observations (ranks over n + 1) with that matrix, to a relative 1e-4.")
def dependence(s):
    got = s.call("fit_dependence", SLEEVES)
    expect.true(isinstance(got, dict) and {"corr", "nu"} <= set(got), f"`fit_dependence(sleeves)` should return a dict with \"corr\" and \"nu\", but it returned {short(got)}.")
    expect.true(np.allclose(np.asarray(got["corr"], dtype=float), R, rtol=1e-9, atol=1e-12), "`fit_dependence(sleeves)[\"corr\"]` should be the Kendall-implied correlation matrix.")
    expect.close(got["nu"], DEP["nu"], rel=1e-4, what='fit_dependence(sleeves)["nu"]')


@check("Every draw comes from rng, and a seed reproduces it", concept="se.reproducibility",
       feedback="Draw the normals and the chi-squares from the `rng` argument only, in both simulating functions.")
def reproducible(s):
    for name in ("simulate_book", "stress_probability"):
        expect.true(not s.uses_global_random(within=name), f"`{name}` draws from global random state instead of `rng`.")
    s.expect_reproducible("simulate_book", X, FITS, DEP, W, 100)


@check("The simulated book's value at risk and expected shortfall", concept="stat.copula_simulation",
       feedback="t copula uniforms with one chi-square per row, through each sleeve's fitted marginal, weighted. A "
       "separate chi-square per sleeve, or a Gaussian copula, gives a thinner joint tail and a smaller figure.")
def book_tail(s):
    book = book_of(s, 200_000, 20261292)
    q = np.quantile(book, 0.01)
    expect.estimate(-q, VAR_200K, VAR_SD, what="the 99% value at risk of simulate_book(..., 200_000, rng)")
    expect.estimate(-book[book <= q].mean(), ES_200K, ES_SD, what="the 99% expected shortfall of simulate_book(..., 200_000, rng)")


@check("Risk figures and honest standard errors", concept="stat.monte_carlo_design",
       feedback="The value at risk is minus the 1% quantile and the expected shortfall the average loss beyond it. Their "
       "standard errors should describe how much the figures would move with another seed: batch the draws, or use the "
       "order-statistic formula with an estimated density.")
def figures(s):
    n = 200_000
    sample = stats.t.rvs(4, size=n, random_state=np.random.default_rng(20261293)) * 0.01
    got = s.call("risk_figures", sample)
    expect.true(isinstance(got, dict) and {"var", "es", "var_se", "es_se"} <= set(got), f"`risk_figures(book)` should return a dict with \"var\", \"es\", \"var_se\" and \"es_se\", but it returned {short(got)}.")
    q = np.quantile(sample, 0.01)
    expect.close(got["var"], -q, kind="closed_form", what='risk_figures(book)["var"]')
    expect.close(got["es"], -sample[sample <= q].mean(), kind="closed_form", what='risk_figures(book)["es"]')
    reps = stats.t.rvs(4, size=(30, n), random_state=np.random.default_rng(20261294)) * 0.01
    qs = np.quantile(reps, 0.01, axis=1)
    var_sd = np.std(-qs, ddof=1)
    es_sd = np.std([-row[row <= qq].mean() for row, qq in zip(reps, qs)], ddof=1)
    for key, sd in (("var_se", var_sd), ("es_se", es_sd)):
        expect.true(0.55 * sd <= got[key] <= 1.8 * sd,
                    f'`risk_figures(book)["{key}"]` is {got[key]:.2e}, but the figure actually varies by about {sd:.2e} from seed to seed at this sample size.')


def stress_runs(s, loss, seeds):
    runs = []
    for seed in seeds:
        got = s.call("stress_probability", X, FITS, DEP, W, loss, 200_000, rng=np.random.default_rng(seed))
        expect.true(hasattr(got, "__len__") and len(got) == 2, f"`stress_probability(...)` should return two numbers (estimate, standard_error), but it returned {short(got)}.")
        runs.append((float(got[0]), float(got[1])))
    return runs


@check("The stress probability: unbiased and efficient", concept="stat.variance_reduction",
       feedback="Importance sampling must weight every draw by the ratio of the true density to the shifted one, or the "
       "estimate is biased; and the shift must send draws towards the book's losses, or nothing is gained. Plain "
       "sampling at 200,000 draws has a standard error of about 5.4e-05.")
def stress(s):
    n = 200_000
    runs = stress_runs(s, 0.05, EFFICIENCY_SEEDS)
    estimate, se = runs[0]
    plain = math.sqrt(P5 * (1 - P5) / n)
    median_se = float(np.median([se for _, se in runs]))
    expect.true(all(se > 0 for _, se in runs) and median_se <= plain / 1.8,
                f"Over {len(runs)} seeds the median reported standard error is {median_se:.2e}; it should be about half of plain "
                f"sampling's {plain:.2e} or less (a variance at least four times smaller, allowing for the noise in a standard error).")
    expect.estimate(estimate, P5, math.sqrt((1.5 * se) ** 2 + P5_SE**2), what="stress_probability(..., loss=0.05, n=200_000, rng)[0]")
    s.expect_reproducible("stress_probability", X, FITS, DEP, W, 0.05, 2000)


@check("FINDINGS: the model's figures", concept="stat.monte_carlo_design",
       feedback="Each simulated figure comes from your own functions with 200,000 draws and a fresh "
       "np.random.default_rng(20261201); the historical figure from the book's actual days; the efficiency is the plain "
       "variance p(1 - p) / n over your squared standard error.")
def findings(s):
    found = s.findings(FIELDS)
    expect.close(found["nu"], DEP["nu"], rel=1e-4, what='FINDINGS["nu"]')
    mine = s.call("risk_figures", s.call("simulate_book", X, FITS, DEP, W, 200_000, rng=np.random.default_rng(20261201)))
    for key, field in (("var", "var99"), ("es", "es99"), ("var_se", "var99_se"), ("es_se", "es99_se")):
        expect.close(found[field], mine[key], rel=1e-6, what=f'FINDINGS["{field}"]')
    expect.estimate(found["var99"], VAR_200K, VAR_SD, what='FINDINGS["var99"]')
    expect.estimate(found["var99_gaussian"], GAUSS_VAR_200K, GAUSS_VAR_SD, what='FINDINGS["var99_gaussian"]')
    expect.close(found["var99_historical"], -np.quantile(X @ W, 0.01), kind="closed_form", what='FINDINGS["var99_historical"]')
    p, se = found["p_loss_5pct"], found["p_loss_5pct_se"]
    expect.estimate(p, P5, math.sqrt((1.5 * se) ** 2 + P5_SE**2), what='FINDINGS["p_loss_5pct"]')
    expect.close(found["efficiency"], p * (1 - p) / 200_000 / se**2, rel=1e-6, what='FINDINGS["efficiency"]')
    # Whether the method is four times as efficient is judged over several seeds in the stress checks: one run's
    # reported figure is too noisy to hold to the line.


def broken():
    rng = np.random.default_rng(170)
    n = 200
    x = rng.standard_normal(n)
    y = x.copy(); i = rng.choice(n, 50, replace=False); y[i] = rng.standard_normal(50) * 3
    z = x.copy(); j = rng.choice(n, 50, replace=False); z[j] = rng.standard_normal(50) * 3
    w = -x.copy(); k = rng.choice(n, 50, replace=False); w[k] = rng.standard_normal(50) * 3
    return np.column_stack([x, y, z, w]) * 0.01


@check("Hidden check", hidden=True, category="edge", concept="la.nearest_psd",
       feedback="On hidden returns the Kendall-implied matrix was not positive definite and was not repaired as B1.6 "
       "does: eigenvalues below 1e-8 raised to 1e-8, the matrix rebuilt and rescaled to a unit diagonal.")
def repair(s):
    data = broken()
    got = s.call("fit_dependence", data)
    want = kendall(data)
    # Any floor up to B1.6's default of 1e-6 moves the entries by under 1e-6; another repair (Higham's) by about 2e-3.
    expect.true(np.allclose(np.asarray(got["corr"], dtype=float), want, rtol=0, atol=2e-6), "The repaired matrix is not the one B1.6's method gives.")


@check("Hidden check", hidden=True, category="correctness", concept="stat.variance_reduction",
       feedback="At a hidden loss level the stress probability was biased or no more efficient than plain sampling. The "
       "weights must be exact for any shift, and the shift should suit the loss being estimated.")
def other_level(s):
    n = 200_000
    runs = stress_runs(s, 0.04, (20261296, 20261301, 20261302))
    estimate, se = runs[0]
    plain = math.sqrt(P4 * (1 - P4) / n)
    expect.true(all(se > 0 for _, se in runs) and np.median([se for _, se in runs]) <= plain / 1.8,
                "The estimator should be at least four times as efficient as plain sampling.")
    expect.estimate(estimate, P4, math.sqrt((1.5 * se) ** 2 + P4_SE**2), what="the stress probability at a hidden level")
