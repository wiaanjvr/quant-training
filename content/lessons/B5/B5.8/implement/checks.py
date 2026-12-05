import numpy as np
import pandas as pd
from scipy import optimize, stats

from qcheck import check, expect, short

_level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
LOSSES = -_level.pct_change().dropna()
U = np.quantile(LOSSES, 0.95)
EXC = (LOSSES[LOSSES > U] - U).to_numpy()
MONTHLY = LOSSES.groupby(LOSSES.index.to_period("M")).max().to_numpy()
KEYS = {"xi", "sigma", "se_xi", "se_sigma", "loglik"}


def nll(xi, sigma, y):
    if sigma <= 0 or np.any(1 + xi * y / sigma <= 0):
        return np.inf
    return len(y) * np.log(sigma) + (1 + 1 / xi) * np.log1p(xi * y / sigma).sum()


def reference(y):
    """Independent route: profile likelihood (sigma maximised for each xi), then the analytic gradient differenced
    once for the observed information."""
    y = np.asarray(y, dtype=float)

    def profile(xi):
        low = np.log(max(1e-12, -xi * y.max()) * (1 + 1e-9)) if xi < 0 else np.log(y.mean() * 1e-3)
        r = optimize.minimize_scalar(lambda ls: nll(xi, np.exp(ls), y), bounds=(low, np.log(y.mean() * 1e3)),
                                     method="bounded", options={"xatol": 1e-14})
        return r.fun, np.exp(r.x)

    r = optimize.minimize_scalar(lambda xi: profile(xi)[0], bounds=(-0.45, 1.5), method="bounded", options={"xatol": 1e-13})
    xi = r.x
    loglik, sigma = -profile(xi)[0], profile(xi)[1]

    def grad(p):
        x, s = p
        z = 1 + x * y / s
        return np.array([-np.log(z).sum() / x**2 + (1 + 1 / x) * (y / s / z).sum(),
                         len(y) / s - (x + 1) / s**2 * (y / z).sum()])

    p = np.array([xi, sigma])
    H = np.zeros((2, 2))
    for j in range(2):
        h = 1e-6 * max(abs(p[j]), 1e-3)
        e = np.zeros(2)
        e[j] = h
        H[:, j] = (grad(p + e) - grad(p - e)) / (2 * h)
    se = np.sqrt(np.diag(np.linalg.inv((H + H.T) / 2)))
    return {"xi": xi, "sigma": sigma, "se_xi": se[0], "se_sigma": se[1], "loglik": loglik}


def fitted(s, y, label):
    got = s.call("gpd_fit", y)
    expect.true(isinstance(got, dict) and KEYS <= set(got), f"`gpd_fit({label})` should return a dict with the keys {sorted(KEYS)}, but it returned {short(got)}.")
    return got


def agree(got, want, label):
    for key in ("xi", "sigma"):
        expect.close(got[key], want[key], rel=1e-5, tol=1e-9, what=f'gpd_fit({label})["{key}"]')
    expect.close(got["loglik"], want["loglik"], tol=1e-7, what=f'gpd_fit({label})["loglik"]')


REF = reference(EXC)


@check("The index's tail at the 95% threshold", concept="stat.peaks_over_threshold",
       feedback="Minimise the negative log-likelihood from scipy's estimates with tight tolerances (xatol and fatol near "
       "1e-12): the default tolerances stop early on the flat top of a likelihood fitted to 40 points.")
def index_fit(s):
    agree(fitted(s, EXC, "index exceedances"), REF, "index exceedances")


@check("Agrees with scipy's genpareto", concept="stat.mle",
       feedback="scipy's genpareto uses c = xi, location 0 and scale sigma; fit with floc=0 and the two maximum likelihood "
       "estimates should agree to optimiser precision.")
def scipy_agrees(s):
    got = fitted(s, EXC, "index exceedances")
    c, _, scale = stats.genpareto.fit(EXC, floc=0)
    expect.close(got["xi"], c, rel=1e-3, what='gpd_fit(index exceedances)["xi"]')
    expect.close(got["sigma"], scale, rel=1e-3, what='gpd_fit(index exceedances)["sigma"]')


@check("Standard errors from the observed information", concept="stat.fisher_information",
       feedback="Invert the whole Hessian of the negative log-likelihood and take square roots of its diagonal: the shape "
       "and scale estimates are correlated, so one over the square root of a diagonal entry understates the uncertainty.")
def standard_errors(s):
    got = fitted(s, EXC, "index exceedances")
    for key in ("se_xi", "se_sigma"):
        expect.close(got[key], REF[key], rel=1e-3, what=f'gpd_fit(index exceedances)["{key}"]')
    bounded = stats.genpareto.rvs(-0.3, scale=0.01, size=400, random_state=np.random.default_rng(20261242))
    got, want = fitted(s, bounded, "400 excesses with xi = -0.3"), reference(bounded)
    for key in ("se_xi", "se_sigma"):
        expect.close(got[key], want[key], rel=1e-3, what=f'gpd_fit(400 excesses with xi = -0.3)["{key}"]')


@check("A thin tail and a bounded one", category="edge", concept="stat.tail_index",
       feedback="The shape can be near zero (an exponential tail) or negative (a tail with an end point). For a negative "
       "shape the support ends at -sigma / xi: return an infinite negative log-likelihood beyond it, never a NaN.")
def other_shapes(s):
    expo = np.random.default_rng(20261241).exponential(0.01, 400)
    agree(fitted(s, expo, "400 exponential excesses"), reference(expo), "400 exponential excesses")
    bounded = stats.genpareto.rvs(-0.3, scale=0.01, size=400, random_state=np.random.default_rng(20261242))
    agree(fitted(s, bounded, "400 excesses with xi = -0.3"), reference(bounded), "400 excesses with xi = -0.3")


@check("Value at risk and expected shortfall", concept="stat.peaks_over_threshold",
       feedback="VaR = u + sigma / xi * ((n / N_u * (1 - q))^(-xi) - 1) and ES = (VaR + sigma - xi u) / (1 - xi). The VaR "
       "is the loss whose fitted tail probability, N_u / n times the GPD's survival function, equals 1 - q.")
def var_es(s):
    n, nu = len(LOSSES), len(EXC)
    for q in (0.99, 0.999, 1 - 1 / 12_600):
        var = s.call("pot_var", U, REF["xi"], REF["sigma"], n, nu, q)
        tail = nu / n * stats.genpareto.sf(var - U, REF["xi"], 0, REF["sigma"])
        expect.close(tail, 1 - q, rel=1e-9, what=f"the fitted tail probability beyond pot_var(..., q={q:.6f})")
        es = s.call("pot_es", U, REF["xi"], REF["sigma"], n, nu, q)
        want = (var + REF["sigma"] - REF["xi"] * U) / (1 - REF["xi"])
        expect.close(es, want, kind="closed_form", what=f"pot_es(..., q={q:.6f})")


def gev_reference(m):
    """Independent route: the GEV log-likelihood written out in the lesson's convention, maximised by Powell from
    several starting shapes, over (xi, mu, log sigma)."""
    m = np.asarray(m, dtype=float)

    def nll_gev(p):
        xi, mu, sigma = p[0], p[1], np.exp(p[2])
        t = 1 + xi * (m - mu) / sigma
        if np.any(t <= 0):
            return np.inf
        return len(m) * np.log(sigma) + (1 + 1 / xi) * np.log(t).sum() + (t ** (-1 / xi)).sum()

    best = None
    for xi0 in (-0.2, 0.1, 0.4):
        r = optimize.minimize(nll_gev, [xi0, np.median(m), np.log(m.std())], method="Powell",
                              options={"xtol": 1e-12, "ftol": 1e-15, "maxiter": 100_000})
        if best is None or r.fun < best.fun:
            best = r
    return {"xi": best.x[0], "mu": best.x[1], "sigma": np.exp(best.x[2])}


GEV_REF = gev_reference(MONTHLY)


@check("The GEV shape in the lesson's sign", concept="stat.block_maxima",
       feedback="scipy's genextreme uses c = -xi. Return xi = -c, so that a fat tail has a positive shape, as the GPD's does.")
def gev(s):
    frechet = stats.genextreme.rvs(-0.3, size=3000, random_state=np.random.default_rng(20261243))
    got = s.call("gev_fit", frechet)
    expect.true(isinstance(got, dict) and {"xi", "mu", "sigma"} <= set(got), f"`gev_fit(3,000 maxima)` should return a dict with \"xi\", \"mu\" and \"sigma\", but it returned {short(got)}.")
    xi = got["xi"]
    expect.true(xi > 0.15, f'`gev_fit` of 3,000 maxima from a fat tail with xi = 0.3 gave xi = {xi:.3f}: check the sign of scipy\'s c.')


@check("The GEV at the maximum of the likelihood", category="numerical", concept="stat.mle",
       feedback="scipy's genextreme.fit stops short of the maximum on the 36 monthly maxima (its default tolerances are "
       "absolute, and the location and scale are about 0.01). Start from its estimates and minimise the negative "
       "log-likelihood with tight tolerances, as for the GPD.")
def gev_maximum(s):
    got = s.call("gev_fit", MONTHLY)
    expect.true(isinstance(got, dict) and {"xi", "mu", "sigma"} <= set(got), f"`gev_fit(monthly maxima)` should return a dict with \"xi\", \"mu\" and \"sigma\", but it returned {short(got)}.")
    for key in ("xi", "mu", "sigma"):
        expect.close(got[key], GEV_REF[key], rel=1e-4, what=f'gev_fit(monthly maxima)["{key}"]')


@check("Lists are accepted and nothing is changed", category="quality", concept="stat.mle",
       feedback="Convert the exceedances into a new float array; never sort or shift the caller's data in place.")
def inputs(s):
    fitted(s, EXC.tolist(), "a list of exceedances")
    s.expect_no_mutation("gpd_fit", EXC.copy())
    s.expect_no_mutation("gev_fit", MONTHLY.copy())


@check("The exponential-tail limits at shape zero", category="edge", concept="stat.peaks_over_threshold",
       feedback="At xi = 0 the GPD quantile is the exponential limit: the excess is sigma times "
       "-log((n / N_u)(1 - q)), and expected shortfall adds sigma to value at risk.")
def zero_shape(s):
    n, nu, u, sigma, q = 1000, 50, 0.02, 0.006, 0.999
    ratio = n / nu * (1 - q)
    var = u - sigma * np.log(ratio)
    expect.close(s.call("pot_var", u, 0.0, sigma, n, nu, q), var, kind="closed_form",
                 what="pot_var(..., xi=0, ...)")
    expect.close(s.call("pot_es", u, 0.0, sigma, n, nu, q), var + sigma, kind="closed_form",
                 what="pot_es(..., xi=0, ...)")
