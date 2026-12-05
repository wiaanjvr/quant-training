import math

import numpy as np
import pandas as pd
from scipy import optimize, stats

from qcheck import check, expect, short

RETURNS = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna().to_numpy()


def t_max(x):
    """Reference maximum: Nelder-Mead over (loc, log scale, log df) with df bounded to [1, 1000], started from
    scipy's own fit (clipped into the bounds) and polished to tight tolerances."""
    x = np.asarray(x, dtype=float)
    d0, l0, s0 = stats.t.fit(x)
    f = lambda p: -stats.t.logpdf(x, math.exp(p[2]), p[0], math.exp(p[1])).sum()
    start = [l0, math.log(s0), math.log(min(max(d0, 1.0001), 999.0))]
    res = optimize.minimize(f, start, method="Nelder-Mead", bounds=[(None, None), (None, None), (0.0, math.log(1000.0))],
                            options={"xatol": 1e-11, "fatol": 1e-11, "maxiter": 40000})
    theta = np.array([math.exp(res.x[2]), res.x[0], math.exp(res.x[1])])
    return theta, -res.fun


def hessian(f, theta, rel=3e-4):
    """Second differences on the diagonal, four-point differences off it: a different scheme from the brief's."""
    theta = np.asarray(theta, dtype=float)
    h = rel * np.maximum(np.abs(theta), 1e-8)
    k = len(theta)
    H = np.empty((k, k))
    f0 = f(theta)
    for i in range(k):
        e = np.zeros(k)
        e[i] = h[i]
        H[i, i] = (f(theta + e) - 2 * f0 + f(theta - e)) / h[i] ** 2
        for j in range(i + 1, k):
            d = np.zeros(k)
            d[j] = h[j]
            H[i, j] = H[j, i] = (f(theta + e + d) - f(theta + e - d) - f(theta - e + d) + f(theta - e - d)) / (4 * h[i] * h[j])
    return H


def t_nll(x):
    return lambda p: -stats.t.logpdf(x, p[0], p[1], p[2]).sum()


TH, LL = t_max(RETURNS)
SE_T = np.sqrt(np.diag(np.linalg.inv(hessian(t_nll(RETURNS), TH))))


def fit(s, name, data, label, keys):
    got = s.call(name, data)
    expect.true(isinstance(got, dict) and set(keys) <= set(got),
                f"`{name}({label})` should return a dict with the keys {sorted(keys)}, but it returned {short(got)}.")
    return got


def agree_t(s, x, label):
    """The player's t fit reaches the maximum, at the maximum's parameters, with a zero gradient there."""
    got = fit(s, "t_fit", x, label, ("df", "loc", "scale", "loglik"))
    theta, ll = t_max(x)
    mine = np.array([float(got["df"]), float(got["loc"]), float(got["scale"])])
    expect.true(np.all(np.isfinite(mine)) and mine[0] >= 1 - 1e-9 and mine[0] <= 1000 + 1e-6 and mine[2] > 0,
                f"`t_fit({label})` should give df between 1 and 1000 and a positive scale, but gave {short(got)}.")
    expect.close(got["loglik"], float(stats.t.logpdf(x, *mine).sum()), kind="closed_form",
                 what=f't_fit({label})["loglik"], the log-likelihood at your own df, loc and scale')
    expect.close(got["loglik"], ll, kind="numerical", what=f't_fit({label})["loglik"]')
    se = np.sqrt(np.diag(np.linalg.inv(hessian(t_nll(x), theta))))
    for i, key in enumerate(("df", "loc", "scale")):
        if key == "df" and theta[0] in (1.0, 1000.0):
            expect.close(mine[0], theta[0], tol=1e-4, what=f't_fit({label})["df"]')
            continue
        expect.true(abs(mine[i] - theta[i]) <= 0.1 * se[i],
                    f'`t_fit({label})["{key}"]` gave {mine[i]:.6g}; the maximum is at {theta[i]:.6g}, and yours is more '
                    f"than a tenth of a standard error ({se[i]:.3g}) away. The optimiser stopped before the peak.")
    return mine, se


@check("normal_fit: the index's normal, in closed form", concept="stat.mle",
       feedback="The normal's maximum likelihood estimates are the sample mean and the standard deviation dividing by n "
       "(`x.std()`, ddof=0); the log-likelihood is the sum of `stats.norm.logpdf` at those values.")
def normal_index(s):
    got = fit(s, "normal_fit", RETURNS, "returns", ("mu", "sigma", "loglik", "se_mu", "se_sigma"))
    mu, sigma = stats.norm.fit(RETURNS)
    n = len(RETURNS)
    expect.close(got["mu"], mu, kind="closed_form", what='normal_fit(returns)["mu"]')
    expect.close(got["sigma"], sigma, kind="closed_form", what='normal_fit(returns)["sigma"]')
    expect.close(got["loglik"], float(stats.norm.logpdf(RETURNS, mu, sigma).sum()), kind="closed_form",
                 what='normal_fit(returns)["loglik"]')
    expect.close(got["se_mu"], sigma / math.sqrt(n), kind="closed_form", what='normal_fit(returns)["se_mu"]')
    expect.close(got["se_sigma"], sigma / math.sqrt(2 * n), kind="closed_form", what='normal_fit(returns)["se_sigma"]')


@check("normal_fit divides by n", category="edge", concept="stat.estimators",
       feedback="Setting the derivative of the log-likelihood with respect to sigma to zero gives the sum of squared "
       "deviations over n, not n - 1. For 1, 2, 3, 4 that is sqrt(5 / 4), not sqrt(5 / 3): the MLE is the biased "
       "estimator, and this is the one place the module uses ddof=0.")
def normal_ddof(s):
    got = fit(s, "normal_fit", [1.0, 2.0, 3.0, 4.0], "[1.0, 2.0, 3.0, 4.0]", ("sigma", "loglik"))
    expect.close(got["sigma"], math.sqrt(1.25), kind="closed_form", what='normal_fit([1.0, 2.0, 3.0, 4.0])["sigma"]')
    expect.close(got["loglik"], float(stats.norm.logpdf([1, 2, 3, 4], 2.5, math.sqrt(1.25)).sum()), kind="closed_form",
                 what='normal_fit([1.0, 2.0, 3.0, 4.0])["loglik"]')


@check("exponential_fit: four waits by hand, and a longer record against scipy", concept="stat.fisher_information",
       feedback="The rate is one over the mean wait; the log-likelihood is n log(rate) - rate x (total wait); the "
       "observed information is n / rate^2, so the standard error is rate / sqrt(n). `stats.expon.fit(waits, floc=0)` "
       "returns (0, mean wait): its scale is one over the rate.")
def exponential(s):
    got = fit(s, "exponential_fit", [2.0, 5.0, 3.0, 10.0], "[2, 5, 3, 10]", ("rate", "loglik", "rate_se"))
    expect.close(got["rate"], 0.2, kind="closed_form", what='exponential_fit([2, 5, 3, 10])["rate"]')
    expect.close(got["loglik"], 4 * math.log(0.2) - 4, kind="closed_form", what='exponential_fit([2, 5, 3, 10])["loglik"]')
    expect.close(got["rate_se"], 0.1, kind="closed_form", what='exponential_fit([2, 5, 3, 10])["rate_se"]')
    waits = np.random.default_rng(20261210).exponential(14.0, 60).round(2) + 0.01
    got = fit(s, "exponential_fit", waits, "60 waits", ("rate", "loglik", "rate_se"))
    _, scale = stats.expon.fit(waits, floc=0)
    expect.close(got["rate"], 1 / scale, kind="closed_form", what='exponential_fit(60 waits)["rate"]')
    expect.close(got["loglik"], float(stats.expon.logpdf(waits, scale=scale).sum()), kind="closed_form",
                 what='exponential_fit(60 waits)["loglik"]')
    expect.close(got["rate_se"], 1 / scale / math.sqrt(60), kind="closed_form", what='exponential_fit(60 waits)["rate_se"]')


@check("t_fit: the index's maximum, and a zero gradient there", concept="stat.mle",
       feedback="Minimise the negative log-likelihood with `scipy.optimize.minimize` and make sure it converged: "
       "optimising over (log df, loc, log scale) puts the parameters on similar scales, and tight tolerances help. At a "
       "maximum the gradient is zero: if a small step in any parameter still raises the log-likelihood, the optimiser "
       "stopped early. Start near the median, the standard deviation and about 5 degrees of freedom.")
def t_index(s):
    mine, se = agree_t(s, RETURNS, "returns")
    f = t_nll(RETURNS)
    for i, key in enumerate(("df", "loc", "scale")):
        h = 1e-4 * se[i]
        up, down = mine.copy(), mine.copy()
        up[i] += h
        down[i] -= h
        slope = (f(down) - f(up)) / (2 * h)                     # d log L / d theta_i
        expect.true(abs(slope * se[i]) < 0.1,
                    f"At your t_fit(returns) estimate the log-likelihood still changes by {slope * se[i]:.3g} per "
                    f"standard error of {key}: the gradient is not zero, so it is not the maximum.")


@check("t_fit on a volatile share, and on returns in percent", category="edge", concept="stat.mle",
       feedback="A fit must work at any scale: start from values computed from the data (the median and the standard "
       "deviation), never from fixed numbers like 0.01, and let the optimiser's steps scale with the parameters. "
       "Multiplying the data by 100 multiplies loc and scale by 100 and leaves df unchanged.")
def t_scale(s):
    closes = pd.read_csv("prices.csv", parse_dates=["date"])
    hld = closes[closes["ticker"] == "HLD"].set_index("date")["close"].pct_change().dropna().to_numpy()
    agree_t(s, hld, "HLD's returns")
    agree_t(s, 100 * RETURNS, "100 * returns")


@check("t_fit keeps df within its bounds", category="edge", concept="ds.scipy_optimize",
       feedback="On a sample with tails heavier than any t with one degree of freedom, the unconstrained maximum has df "
       "below 1. The brief bounds df to [1, 1000]: maximise within the bounds (bounds with L-BFGS-B, or clip a "
       "log-parameterised df), and the best fit then sits on the bound.")
def t_bounds(s):
    heavy = 0.01 * np.random.default_rng(20261211).standard_t(0.7, 400)
    mine, _ = agree_t(s, heavy, "a very heavy-tailed sample")
    expect.close(mine[0], 1.0, tol=1e-4, what='t_fit(a very heavy-tailed sample)["df"]')


@check("hessian_se: the normal's standard errors", concept="stat.fisher_information",
       feedback="Take the Hessian of the negative log-likelihood by central differences, with a step proportional to "
       "each parameter's size, invert it, and return the square roots of the diagonal. At the normal's MLE that gives "
       "sigma / sqrt(n) and sigma / sqrt(2n).")
def se_normal(s):
    mu, sigma = RETURNS.mean(), RETURNS.std()
    nll = lambda p: -stats.norm.logpdf(RETURNS, p[0], p[1]).sum()
    got = s.call("hessian_se", nll, np.array([mu, sigma]))
    n = len(RETURNS)
    expect.true(len(np.ravel(got)) == 2, f"`hessian_se(normal negloglik, [mu, sigma])` should give 2 standard errors, but gave {short(got)}.")
    expect.close(np.ravel(got)[0], sigma / math.sqrt(n), rel=1e-3, what="hessian_se(normal negloglik, [mu, sigma])[0]")
    expect.close(np.ravel(got)[1], sigma / math.sqrt(2 * n), rel=1e-3, what="hessian_se(normal negloglik, [mu, sigma])[1]")


@check("hessian_se inverts the whole matrix", concept="stat.fisher_information",
       feedback="With correlated estimates, the variance of each is a diagonal entry of the inverse Hessian, not one over "
       "the Hessian's own diagonal entry. For a quadratic with Hessian [[4, 3], [3, 4]] the standard errors are "
       "sqrt(4 / 7) each, not 1 / 2.")
def se_correlated(s):
    A = np.array([[4.0, 3.0], [3.0, 4.0]])
    centre = np.array([2.0, -1.0])
    nll = lambda p: 0.5 * (np.asarray(p) - centre) @ A @ (np.asarray(p) - centre) + 10.0
    got = np.ravel(s.call("hessian_se", nll, centre))
    want = np.sqrt(np.diag(np.linalg.inv(A)))
    expect.true(len(got) == 2, f"`hessian_se(quadratic, [2.0, -1.0])` should give 2 standard errors, but gave {short(got)}.")
    for i in range(2):
        expect.close(got[i], want[i], rel=1e-4, what=f"hessian_se(quadratic with Hessian [[4, 3], [3, 4]], [2.0, -1.0])[{i}]")


@check("hessian_se: the index's t", category="numerical", concept="stat.fisher_information",
       feedback="Each standard error is the square root of a diagonal entry of the inverse of the whole Hessian. The three "
       "parameters have very different sizes (about 3.7, 0.0002 and 0.007), so each difference step should be a small "
       "fraction of its own parameter's size. Central-difference Hessians at sensible steps agree to better than 1%.")
def se_t(s):
    got = np.ravel(s.call("hessian_se", t_nll(RETURNS), TH.copy()))
    expect.true(len(got) == 3, f"`hessian_se(t negloglik, [df, loc, scale])` should give 3 standard errors, but gave {short(got)}.")
    for i, key in enumerate(("df", "loc", "scale")):
        expect.close(got[i], SE_T[i], rel=1e-2, what=f"hessian_se(t negloglik, [df, loc, scale])[{i}], the standard error of {key}")


@check("Lists are accepted and nothing is changed", category="quality", concept="stat.likelihood",
       feedback="Convert inputs with `np.asarray(..., dtype=float)` into new arrays; never sort, centre or overwrite "
       "the caller's data, and never change the parameter array you are given.")
def no_mutation(s):
    fit(s, "normal_fit", list(RETURNS[:50]), "a list", ("mu", "sigma"))
    fit(s, "exponential_fit", [2.0, 5.0, 3.0, 10.0], "a list", ("rate",))
    s.expect_no_mutation("normal_fit", RETURNS[:200].copy())
    s.expect_no_mutation("t_fit", RETURNS[:300].copy())
    s.expect_no_mutation("hessian_se", t_nll(RETURNS), TH.copy())
