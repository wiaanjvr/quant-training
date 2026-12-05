import math

import numpy as np
import pandas as pd
from scipy import integrate, optimize, special, stats

from qcheck import check, expect, short

_p = pd.read_csv("prices.csv", parse_dates=["date"])
_sec = pd.read_csv("securities.csv").set_index("ticker")["sector"]
_r = _p.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
SLEEVES = pd.DataFrame({n: _r[_sec.index[_sec == n]].mean(axis=1) for n in ("Financials", "Real Estate")})
U = SLEEVES.rank().to_numpy() / (len(SLEEVES) + 1)
FIELDS = {"nu": "number", "loglik_t": "number", "loglik_gaussian": "number", "tail_dependence": "number",
          "joint_days_observed": "number", "joint_days_gaussian": "number", "joint_days_t": "number", "verdict": "text"}
# Mean and spread of the fitted nu for 3,000 draws of a t(5) copula with correlation 0.4, over 150 samples
# (b5b_keys_and_drills.py; the maximum likelihood estimate is slightly biased downwards at this sample size)
NU_MEAN_5, NU_SD_5 = 4.921, 0.534


def loglik(u, corr, nu):
    """Independent route: the t copula density written out with gamma functions."""
    x = stats.t.ppf(u, nu)
    d = u.shape[1]
    q = np.einsum("ij,jk,ik->i", x, np.linalg.inv(corr), x)
    joint = (special.gammaln((nu + d) / 2) - special.gammaln(nu / 2) - d / 2 * math.log(nu * math.pi)
             - 0.5 * np.linalg.slogdet(corr)[1] - (nu + d) / 2 * np.log1p(q / nu))
    marg = special.gammaln((nu + 1) / 2) - special.gammaln(nu / 2) - 0.5 * math.log(nu * math.pi) - (nu + 1) / 2 * np.log1p(x**2 / nu)
    return float(np.sum(joint - marg.sum(axis=1)))


def gauss_loglik(u, corr):
    z = stats.norm.ppf(u)
    q = np.einsum("ij,jk,ik->i", z, np.linalg.inv(corr), z)
    return float(np.sum(-0.5 * np.linalg.slogdet(corr)[1] - 0.5 * (q - (z**2).sum(axis=1))))


def kendall(x):
    x = np.asarray(x, dtype=float)
    d = x.shape[1]
    R = np.eye(d)
    for i in range(d):
        for j in range(i + 1, d):
            R[i, j] = R[j, i] = math.sin(math.pi / 2 * stats.kendalltau(x[:, i], x[:, j])[0])
    return R


def fit(x):
    x = np.asarray(x, dtype=float)
    u = np.column_stack([stats.rankdata(x[:, j]) for j in range(x.shape[1])]) / (len(x) + 1)
    R = kendall(x)
    grid = np.exp(np.linspace(np.log(2), np.log(200), 400))
    k = int(np.argmax([loglik(u, R, v) for v in grid]))
    lo, hi = grid[max(k - 1, 0)], grid[min(k + 1, len(grid) - 1)]
    nu = optimize.minimize_scalar(lambda v: -loglik(u, R, v), bounds=(lo, hi), method="bounded", options={"xatol": 1e-10}).x
    return {"corr": R, "nu": nu, "loglik": loglik(u, R, nu)}


def bvn(a, rho):
    c = math.sqrt(1 - rho**2)
    return integrate.quad(lambda x: stats.norm.pdf(x) * stats.norm.cdf((a - rho * x) / c), -np.inf, a, epsabs=1e-14)[0]


REF = fit(SLEEVES)


def t_sample(nu, rho, n, seed):
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((n, 2)) @ np.linalg.cholesky([[1, rho], [rho, 1]]).T
    return z / np.sqrt(rng.chisquare(nu, (n, 1)) / nu) * np.array([0.01, 0.02])


@check("The t copula log-likelihood", concept="stat.copulas",
       feedback="Transform the uniforms with the t quantile at nu, take the multivariate t log density with the "
       "correlation as its shape, and subtract the univariate t log densities of each coordinate.")
def t_loglik(s):
    R = REF["corr"]
    for nu in (3.0, 4.1, 30.0):
        expect.close(s.call("t_copula_loglik", U, R, nu), loglik(U, R, nu), rel=1e-9, what=f"t_copula_loglik(u, corr, {nu})")
    u3 = np.random.default_rng(20261264).uniform(0.01, 0.99, (50, 3))
    R3 = np.array([[1, 0.3, 0.2], [0.3, 1, 0.5], [0.2, 0.5, 1]])
    expect.close(s.call("t_copula_loglik", u3, R3, 6.0), loglik(u3, R3, 6.0), rel=1e-9, what="t_copula_loglik(three-column u, corr, 6.0)")


@check("The sleeves' degrees of freedom by maximum likelihood", concept="stat.mle",
       feedback="With the Kendall correlation fixed, maximise the copula log-likelihood over nu alone (optimising log nu "
       "keeps it positive) with tight tolerances.")
def sleeves_fit(s):
    got = s.call("fit_t_copula", SLEEVES)
    expect.true(isinstance(got, dict) and {"corr", "nu", "loglik"} <= set(got), f"`fit_t_copula(sleeves)` should return a dict with \"corr\", \"nu\" and \"loglik\", but it returned {short(got)}.")
    expect.close(got["nu"], REF["nu"], rel=1e-4, what='fit_t_copula(sleeves)["nu"]')
    expect.close(got["loglik"], REF["loglik"], tol=1e-6, what='fit_t_copula(sleeves)["loglik"]')
    expect.close(np.asarray(got["corr"])[0, 1], REF["corr"][0, 1], kind="closed_form", what='fit_t_copula(sleeves)["corr"][0, 1]')


@check("A known nu is recovered", concept="stat.tail_dependence",
       feedback="On 3,000 draws from a t copula with 5 degrees of freedom the fitted nu should land near 5. The "
       "marginals do not matter: the fit uses ranks only.")
def known(s):
    got = s.call("fit_t_copula", t_sample(5.0, 0.4, 3000, 20261265))
    expect.estimate(got["nu"], NU_MEAN_5, NU_SD_5, what='fit_t_copula(3,000 draws of a t(5) copula)["nu"]')


@check("Gaussian data pushes nu up", category="edge", concept="stat.tail_dependence",
       feedback="Data from a Gaussian copula has no tail dependence, so the likelihood keeps rising with nu: the fit "
       "should reach the large end of the range, not stop at a moderate value.")
def gaussian_data(s):
    z = np.random.default_rng(20261266).multivariate_normal([0, 0], [[1, 0.5], [0.5, 1]], 3000)
    got = s.call("fit_t_copula", z)
    expect.true(got["nu"] > 30, f'`fit_t_copula(3,000 Gaussian draws)["nu"]` is {got["nu"]:.1f}; Gaussian data should push it towards 200.')


@check("FINDINGS: two copulas and twelve days", concept="prob.joint",
       feedback="The Gaussian log-likelihood uses the same Kendall correlation. Expected joint days are each copula's "
       "probability that both uniforms are at or below 0.05, times 782; the t copula's at the fitted nu.")
def findings(s):
    found = s.findings(FIELDS)
    rho, nu = REF["corr"][0, 1], REF["nu"]
    expect.close(found["nu"], nu, rel=1e-4, what='FINDINGS["nu"]')
    expect.close(found["loglik_t"], REF["loglik"], tol=1e-6, what='FINDINGS["loglik_t"]')
    expect.close(found["loglik_gaussian"], gauss_loglik(U, REF["corr"]), rel=1e-9, what='FINDINGS["loglik_gaussian"]')
    expect.close(found["tail_dependence"], 2 * stats.t.cdf(-math.sqrt((nu + 1) * (1 - rho) / (1 + rho)), nu + 1), rel=1e-4, what='FINDINGS["tail_dependence"]')
    expect.equal(int(found["joint_days_observed"]), int(np.all(U <= 0.05, axis=1).sum()), what='FINDINGS["joint_days_observed"]')
    pg = bvn(stats.norm.ppf(0.05), rho)
    x = stats.t.ppf(0.05, nu)
    pt = integrate.quad(lambda w: bvn(x * math.sqrt(w / nu), rho) * stats.chi2.pdf(w, nu), 0, np.inf, limit=200)[0]
    for key, p in (("joint_days_gaussian", pg), ("joint_days_t", pt)):
        expect.estimate(found[key], p * 782, 782 * math.sqrt(p * (1 - p) / 1_000_000), what=f'FINDINGS["{key}"]')


@check("Nothing passed in is changed", category="quality", concept="stat.copulas",
       feedback="Rank and transform into new arrays; never sort the caller's returns or overwrite the correlation.")
def no_mutation(s):
    s.expect_no_mutation("fit_t_copula", SLEEVES.copy())
    s.expect_no_mutation("t_copula_loglik", U.copy(), REF["corr"].copy(), 4.0)


@check("Hidden check", hidden=True, category="correctness", concept="stat.copulas",
       feedback="On hidden data with three columns the fit was wrong. The correlation matrix needs every pair's tau, and "
       "the multivariate density the whole matrix.")
def three_columns(s):
    rng = np.random.default_rng(20261267)
    z = rng.multivariate_normal([0, 0, 0], [[1, 0.5, 0.3], [0.5, 1, 0.4], [0.3, 0.4, 1]], 1500)
    x = z / np.sqrt(rng.chisquare(6, (1500, 1)) / 6)
    got = s.call("fit_t_copula", x)
    expect.close(got["nu"], fit(x)["nu"], rel=1e-4, what='fit_t_copula(hidden three-column data)["nu"]')


@check("Hidden check", hidden=True, category="edge", concept="stat.copulas",
       feedback="A hidden case passes a plain NumPy array rather than a DataFrame, with returns on very different scales. "
       "Ranks make the copula independent of the marginals' scale.")
def scales(s):
    x = t_sample(4.0, 0.6, 1000, 20261268) * np.array([1.0, 50.0])
    got = s.call("fit_t_copula", x)
    expect.close(got["nu"], fit(x)["nu"], rel=1e-4, what='fit_t_copula(hidden array)["nu"]')
