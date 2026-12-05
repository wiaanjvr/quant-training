import math

import numpy as np
import pandas as pd
from scipy import integrate, stats

from qcheck import check, expect, short

_p = pd.read_csv("prices.csv", parse_dates=["date"])
_sec = pd.read_csv("securities.csv").set_index("ticker")["sector"]
_r = _p.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
SLEEVES = pd.DataFrame({n: _r[_sec.index[_sec == n]].mean(axis=1) for n in ("Financials", "Real Estate", "Energy")})
R2 = np.array([[1.0, 0.6], [0.6, 1.0]])
R3 = np.array([[1.0, 0.5, 0.3], [0.5, 1.0, 0.4], [0.3, 0.4, 1.0]])


def bvn(a, rho):
    """P(Z1 <= a, Z2 <= a) for standard normals with correlation rho, by one-dimensional quadrature."""
    c = math.sqrt(1 - rho**2)
    return integrate.quad(lambda x: stats.norm.pdf(x) * stats.norm.cdf((a - rho * x) / c), -np.inf, a, epsabs=1e-14, epsrel=1e-12)[0]


def gauss_joint(rho, q):
    return bvn(stats.norm.ppf(q), rho)


def t_joint(rho, nu, q):
    """P(U1 <= q, U2 <= q) for a bivariate t copula: the normal orthant integrated over the shared chi-square."""
    x = stats.t.ppf(q, nu)
    f = lambda w: bvn(x * math.sqrt(w / nu), rho) * stats.chi2.pdf(w, nu)
    return integrate.quad(f, 0, np.inf, limit=200, epsabs=1e-13)[0]


def uniforms(s, name, args, n, d, seed):
    got = s.call(name, *args, n, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, np.ndarray) and got.shape == (n, d), f"`{name}(...)` should return an ({n}, {d}) NumPy array, but it returned {short(got)}.")
    expect.true(np.all((got > 0) & (got < 1)), f"`{name}(...)` should return uniforms strictly between 0 and 1.")
    return got


@check("Pseudo-observations: ranks over n + 1", concept="stat.copulas",
       feedback="Rank each column on its own (average ranks for ties) and divide by n + 1, so that no value is 0 or 1.")
def pseudo(s):
    got = s.call("pseudo_observations", SLEEVES)
    want = np.column_stack([stats.rankdata(SLEEVES.iloc[:, j]) for j in range(3)]) / (len(SLEEVES) + 1)
    expect.true(isinstance(got, np.ndarray) and got.shape == want.shape, f"`pseudo_observations(sleeves)` should return a {want.shape} NumPy array, but it returned {short(got)}.")
    expect.true(np.allclose(got, want, atol=1e-12), "`pseudo_observations(sleeves)` should be each column's ranks divided by n + 1.")
    ties = s.call("pseudo_observations", np.array([[0.01, 0.0], [0.02, 0.0], [0.01, 0.03]]))
    expect.true(np.allclose(ties, np.array([[1.5, 1.5], [3, 1.5], [1.5, 3]]) / 4), "Tied values should share the average of their ranks.")


@check("Copula correlations from Kendall's tau", concept="stat.pearson_spearman",
       feedback="Each off-diagonal entry is sin(pi tau / 2) for that pair of columns, with ones on the diagonal; the "
       "matrix is symmetric.")
def kendall(s):
    got = s.call("kendall_correlation", SLEEVES)
    expect.true(isinstance(got, np.ndarray) and got.shape == (3, 3), f"`kendall_correlation(sleeves)` should return a (3, 3) NumPy array, but it returned {short(got)}.")
    for i, j in ((0, 1), (0, 2), (1, 2)):
        tau = stats.kendalltau(SLEEVES.iloc[:, i], SLEEVES.iloc[:, j])[0]
        expect.close(got[i, j], math.sin(math.pi * tau / 2), kind="closed_form", what=f"kendall_correlation(sleeves)[{i}, {j}]")
        expect.close(got[j, i], got[i, j], kind="closed_form", what=f"kendall_correlation(sleeves)[{j}, {i}]")
    expect.true(np.allclose(np.diag(got), 1.0), "The diagonal should be ones.")


@check("Every draw comes from rng, and a seed reproduces it", concept="se.reproducibility",
       feedback="Draw normals and chi-squares from the `rng` argument only.")
def reproducible(s):
    for name in ("gaussian_copula", "t_copula"):
        expect.true(not s.uses_global_random(within=name), f"`{name}` draws from global random state instead of `rng`.")
    s.expect_reproducible("gaussian_copula", R2, 100)
    s.expect_reproducible("t_copula", R2, 4.0, 100)


@check("Gaussian copula: uniform margins, the right joint tail", concept="stat.copula_simulation",
       feedback="Correlated normals from the Cholesky factor (z @ L.T), then the normal cdf. The joint probability that "
       "both uniforms are at or below 0.05 is the bivariate normal cdf at the 5% quantile.")
def gaussian(s):
    n = 200_000
    u = uniforms(s, "gaussian_copula", (R2,), n, 2, 20261261)
    expect.estimate(float(u[:, 0].mean()), 0.5, math.sqrt(1 / 12 / n), what="gaussian_copula(...)[:, 0].mean()")
    expect.estimate(float(u[:, 1].var()), 1 / 12, math.sqrt((1 / 80 - 1 / 144) / n), what="gaussian_copula(...)[:, 1].var()")
    p = gauss_joint(0.6, 0.05)
    expect.estimate(float(np.mean(np.all(u <= 0.05, axis=1))), p, math.sqrt(p * (1 - p) / n), what="share of gaussian_copula draws with both at or below 0.05")


@check("Three assets: the right correlations", category="edge", concept="stat.correlated_sampling",
       feedback="With three assets the Cholesky factor carries every pair's correlation: transform the uniforms back with "
       "the normal quantile and each pair's correlation should match the matrix you were given.")
def three(s):
    n = 100_000
    u = uniforms(s, "gaussian_copula", (R3,), n, 3, 20261262)
    z = stats.norm.ppf(u)
    for i, j in ((0, 1), (0, 2), (1, 2)):
        rho = R3[i, j]
        expect.estimate(float(np.corrcoef(z[:, i], z[:, j])[0, 1]), rho, (1 - rho**2) / math.sqrt(n), what=f"the normal-score correlation of columns {i} and {j}")


@check("t copula: joint extremes from one shared chi-square", concept="stat.tail_dependence",
       feedback="Divide each row of correlated normals by one sqrt(W / nu) shared by every column, then apply the t cdf "
       "with nu degrees of freedom. A separate W per column keeps the t marginals and destroys the tail dependence.")
def student(s):
    n = 400_000
    u = uniforms(s, "t_copula", (R2, 4.0), n, 2, 20261263)
    expect.estimate(float(u[:, 0].mean()), 0.5, math.sqrt(1 / 12 / n), what="t_copula(...)[:, 0].mean()")
    p = t_joint(0.6, 4.0, 0.01)
    expect.estimate(float(np.mean(np.all(u <= 0.01, axis=1))), p, math.sqrt(p * (1 - p) / n), what="share of t_copula draws with both at or below 0.01")


@check("Tail dependence of a t copula", concept="stat.tail_dependence",
       feedback="2 times the t cdf with nu + 1 degrees of freedom at -sqrt((nu + 1)(1 - rho) / (1 + rho)).")
def tail_dependence(s):
    for rho, nu in ((0.5, 4.0), (0.373, 4.1), (0.9, 30.0), (-0.2, 3.0)):
        want = 2 * stats.t.cdf(-math.sqrt((nu + 1) * (1 - rho) / (1 + rho)), nu + 1)
        expect.close(s.call("t_tail_dependence", rho, nu), want, kind="closed_form", what=f"t_tail_dependence({rho}, {nu})")


@check("Nothing passed in is changed", category="quality", concept="stat.copulas",
       feedback="Rank and convert into new arrays; never sort the caller's data or overwrite the correlation matrix.")
def no_mutation(s):
    s.expect_no_mutation("pseudo_observations", SLEEVES.copy())
    s.expect_no_mutation("kendall_correlation", SLEEVES.copy())
    s.expect_no_mutation("t_copula", R2.copy(), 4.0, 10, rng=np.random.default_rng(1))
