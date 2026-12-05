import math

import numpy as np
import pandas as pd
from scipy import optimize, special, stats

from qcheck import check, expect, short

_p = pd.read_csv("prices.csv", parse_dates=["date"])
_sec = pd.read_csv("securities.csv").set_index("ticker")["sector"]
_r = _p.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
NAMES = ("Financials", "Real Estate", "Industrials", "Consumer Discretionary")
SLEEVES = pd.DataFrame({n: _r[_sec.index[_sec == n]].mean(axis=1) for n in NAMES})
X = SLEEVES.to_numpy()
U = SLEEVES.rank().to_numpy() / (len(X) + 1)
N_REF = 1_000_000
FIELDS = {"nu": "number", "crash_days_observed": "number", "crash_days_gaussian": "number", "crash_days_t": "number",
          "var99_historical": "number", "var99_gaussian": "number", "var99_t": "number", "es99_historical": "number",
          "es99_t": "number", "conclusion": "text"}
# Pooled reference simulations, 320 million days per copula (b5_9_figures.py, master_truths_pooled): the probability
# that all four uniforms are at or below 5% (and 1%), and the book's 99% VaR and ES with their spread per million days
# (the spread of 320 simulations of a million days each).
POOLED = 320_000_000
TRUTH = {"gauss": dict(p5=0.0021127, var=0.024496, var_sd=5.99e-5),
         "t": dict(p5=0.0040247, p1=0.0005194, var=0.025406, var_sd=7.31e-5, es=0.032588, es_sd=1.03e-4)}


def kendall(x):
    d = x.shape[1]
    R = np.eye(d)
    for i in range(d):
        for j in range(i + 1, d):
            R[i, j] = R[j, i] = math.sin(math.pi / 2 * stats.kendalltau(x[:, i], x[:, j])[0])
    return R


def repair(R, floor=1e-8):
    w, V = np.linalg.eigh(R)
    if w.min() >= floor:
        return R
    B = V @ np.diag(np.maximum(w, floor)) @ V.T
    d = np.sqrt(np.diag(B))
    return B / np.outer(d, d)


def t_loglik(u, R, nu):
    x = stats.t.ppf(u, nu)
    d = u.shape[1]
    q = np.einsum("ij,jk,ik->i", x, np.linalg.inv(R), x)
    joint = (special.gammaln((nu + d) / 2) - special.gammaln(nu / 2) - d / 2 * math.log(nu * math.pi)
             - 0.5 * np.linalg.slogdet(R)[1] - (nu + d) / 2 * np.log1p(q / nu))
    return float(np.sum(joint - stats.t.logpdf(x, nu).sum(axis=1)))


R4 = kendall(X)
NU = optimize.minimize_scalar(lambda v: -t_loglik(U, R4, v), bounds=(2, 200), method="bounded", options={"xatol": 1e-10}).x


def simulated(s, data, nu, n, seed, label):
    got = s.call("simulate_sleeves", data, nu, n, rng=np.random.default_rng(seed))
    d = np.asarray(data).shape[1]
    expect.true(isinstance(got, np.ndarray) and got.shape == (n, d), f"`simulate_sleeves({label})` should return an ({n}, {d}) NumPy array, but it returned {short(got)}.")
    return got


def normal_scores(sim):
    return stats.norm.ppf(np.column_stack([stats.rankdata(sim[:, j]) for j in range(sim.shape[1])]) / (len(sim) + 1))


@check("Every draw comes from rng, and a seed reproduces it", concept="stat.copula_simulation",
       feedback="Draw normals and chi-squares from the `rng` argument only.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="simulate_sleeves"), "`simulate_sleeves` draws from global random state instead of `rng`.")
    s.expect_reproducible("simulate_sleeves", SLEEVES, 5.0, 50)


@check("Each sleeve keeps its own distribution", concept="stat.copulas",
       feedback="Put each sleeve's marginal back with np.quantile of that sleeve's own returns at the simulated uniforms: "
       "the simulated values stay within the sleeve's range and share its median.")
def marginals(s):
    n = 200_000
    sim = simulated(s, SLEEVES, None, n, 20261271, "four sleeves, Gaussian, 200,000 days")
    for j, name in enumerate(NAMES):
        expect.true(sim[:, j].min() >= X[:, j].min() - 1e-12 and sim[:, j].max() <= X[:, j].max() + 1e-12,
                    f"Simulated {name} returns should stay within that sleeve's own range of returns.")
        expect.estimate(float(np.mean(sim[:, j] <= np.median(X[:, j]))), 0.5, math.sqrt(0.25 / n), what=f"share of simulated {name} days below its median")


@check("The Gaussian copula's dependence", concept="stat.correlated_sampling",
       feedback="The simulated sleeves' normal scores should carry the Kendall-implied correlations: sin(pi tau / 2) for "
       "every pair, through a Cholesky factor of the whole matrix.")
def gaussian_dependence(s):
    n = 200_000
    z = normal_scores(simulated(s, SLEEVES, None, n, 20261272, "four sleeves, Gaussian, 200,000 days"))
    for i, j in ((0, 1), (0, 3), (2, 3)):
        rho = R4[i, j]
        expect.estimate(float(np.corrcoef(z[:, i], z[:, j])[0, 1]), rho, (1 - rho**2) / math.sqrt(n), what=f"the normal-score correlation of sleeves {i} and {j}")


@check("The t copula's joint crashes", concept="stat.tail_dependence",
       feedback="Divide every row of correlated normals by one shared sqrt(W / nu) before the t cdf. With a separate W per "
       "column the four sleeves almost never reach their 1% tails together.")
def t_crashes(s):
    sim = simulated(s, SLEEVES, NU, N_REF, 20261273, "four sleeves, t, 1,000,000 days")
    p = TRUTH["t"]["p1"]
    share = float(np.mean(np.all(sim <= np.quantile(X, 0.01, axis=0), axis=1)))
    expect.estimate(share, p, math.sqrt(p * (1 - p) * (1 / N_REF + 1 / POOLED)), what="share of simulated days with all four sleeves at or below their 1% quantiles")


@check("FINDINGS: crashes and value at risk", concept="stat.copula_simulation",
       feedback="Fit nu as in the Apply challenge; count observed crashes on the pseudo-observations; each simulation's "
       "crash days are 782 times its share of days with all four at or below their own 5% quantiles; value at risk and "
       "expected shortfall come from the equal-weighted book's 1% quantile.")
def findings(s):
    found = s.findings(FIELDS)
    expect.close(found["nu"], NU, rel=1e-4, what='FINDINGS["nu"]')
    expect.equal(int(found["crash_days_observed"]), int(np.all(U <= 0.05, axis=1).sum()), what='FINDINGS["crash_days_observed"]')
    book = X @ np.full(4, 0.25)
    q = np.quantile(book, 0.01)
    expect.close(found["var99_historical"], -q, kind="closed_form", what='FINDINGS["var99_historical"]')
    expect.close(found["es99_historical"], -book[book <= q].mean(), kind="closed_form", what='FINDINGS["es99_historical"]')
    pooled = math.sqrt(1 + N_REF / POOLED)
    for model, key in (("gauss", "gaussian"), ("t", "t")):
        t = TRUTH[model]
        p = t["p5"]
        expect.estimate(found[f"crash_days_{key}"], 782 * p, 782 * math.sqrt(p * (1 - p) * (1 / N_REF + 1 / POOLED)), what=f'FINDINGS["crash_days_{key}"]')
        expect.estimate(found[f"var99_{key}"], t["var"], t["var_sd"] * pooled, what=f'FINDINGS["var99_{key}"]')
    expect.estimate(found["es99_t"], TRUTH["t"]["es"], TRUTH["t"]["es_sd"] * pooled, what='FINDINGS["es99_t"]')


@check("Nothing passed in is changed", category="quality", concept="stat.copulas",
       feedback="Rank, convert and simulate into new arrays; never sort or overwrite the caller's returns.")
def no_mutation(s):
    s.expect_no_mutation("simulate_sleeves", SLEEVES.copy(), 5.0, 100, rng=np.random.default_rng(1))


def broken():
    rng = np.random.default_rng(170)
    n = 200
    x = rng.standard_normal(n)
    y = x.copy(); i = rng.choice(n, 50, replace=False); y[i] = rng.standard_normal(50) * 3
    z = x.copy(); j = rng.choice(n, 50, replace=False); z[j] = rng.standard_normal(50) * 3
    w = -x.copy(); k = rng.choice(n, 50, replace=False); w[k] = rng.standard_normal(50) * 3
    return np.column_stack([x, y, z, w]) * 0.01


@check("Hidden check", hidden=True, category="edge", concept="la.positive_definite",
       feedback="A hidden set of returns gives a Kendall-implied matrix that is not positive definite, and the simulation "
       "either failed or used the wrong dependence. Check the smallest eigenvalue and repair as B1.6 does before taking "
       "the Cholesky factor.")
def not_positive_definite(s):
    data = broken()
    R = repair(kendall(data))
    n = 200_000
    z = normal_scores(simulated(s, data, None, n, 20261274, "hidden returns, Gaussian"))
    for i, j in ((0, 1), (1, 3)):
        rho = R[i, j]
        expect.estimate(float(np.corrcoef(z[:, i], z[:, j])[0, 1]), rho, (1 - rho**2) / math.sqrt(n), what=f"a hidden normal-score correlation")


@check("Hidden check", hidden=True, category="edge", concept="stat.copulas",
       feedback="A hidden case passes two sleeves as a plain NumPy array. The function should work for any number of "
       "columns and either kind of input.")
def two_columns(s):
    data = X[:, :2].copy()
    sim = simulated(s, data, 4.0, 100_000, 20261275, "two sleeves as an array, t")
    expect.true(np.all(sim[:, 1] >= data[:, 1].min() - 1e-12), "Simulated values should stay within each sleeve's range.")
