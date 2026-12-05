import numpy as np
import pandas as pd
from scipy import optimize, stats

from qcheck import check, expect, short

NAMES = ("Financials", "Technology", "Energy", "Real Estate", "Utilities")
_p = pd.read_csv("prices.csv", parse_dates=["date"])
_sec = pd.read_csv("securities.csv").set_index("ticker")["sector"]
_r = _p.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
SLEEVES = pd.DataFrame({n: _r[_sec.index[_sec == n]].mean(axis=1) for n in NAMES})
KEYS = {"threshold", "xi", "sigma", "se_xi", "n_exceed", "n", "loglik", "loglik_exponential"}
FIELDS = {"xi_min": "number", "xi_max": "number", "xi_technology": "number", "se_xi_technology": "number",
          "lr_technology": "number", "p_technology": "number", "rejections": "number", "tail_note": "text"}


def nll(xi, sigma, y):
    if sigma <= 0 or np.any(1 + xi * y / sigma <= 0):
        return np.inf
    return len(y) * np.log(sigma) + (1 + 1 / xi) * np.log1p(xi * y / sigma).sum()


def reference(returns, fraction=0.10):
    """Profile likelihood for the fit; analytic gradient differenced once for the observed information."""
    losses = -np.asarray(returns, dtype=float)
    u = np.quantile(losses, 1 - fraction)
    y = losses[losses > u] - u

    def profile(xi):
        low = np.log(-xi * y.max() * (1 + 1e-9)) if xi < 0 else np.log(y.mean() * 1e-3)
        r = optimize.minimize_scalar(lambda ls: nll(xi, np.exp(ls), y), bounds=(low, np.log(y.mean() * 1e3)), method="bounded", options={"xatol": 1e-14})
        return r.fun, np.exp(r.x)

    xi = optimize.minimize_scalar(lambda v: profile(v)[0], bounds=(-0.45, 1.2), method="bounded", options={"xatol": 1e-13}).x
    sigma = profile(xi)[1]

    def grad(p):
        x, s = p
        z = 1 + x * y / s
        return np.array([-np.log(z).sum() / x**2 + (1 + 1 / x) * (y / s / z).sum(), len(y) / s - (x + 1) / s**2 * (y / z).sum()])

    p = np.array([xi, sigma])
    H = np.column_stack([(grad(p + e) - grad(p - e)) / (2 * e.sum()) for e in np.diag(1e-6 * np.maximum(np.abs(p), 1e-3))])
    return {"threshold": u, "xi": xi, "sigma": sigma, "se_xi": np.sqrt(np.linalg.inv((H + H.T) / 2)[0, 0]),
            "n_exceed": len(y), "n": len(losses), "loglik": -nll(xi, sigma, y), "loglik_exponential": -len(y) * np.log(y.mean()) - len(y)}


def quantile(returns, fit, u):
    u = np.atleast_1d(np.asarray(u, dtype=float))
    out = np.quantile(np.asarray(returns, dtype=float), u)
    p = fit["n_exceed"] / fit["n"]
    tail = u < p
    out[tail] = -(fit["threshold"] + fit["sigma"] / fit["xi"] * ((u[tail] / p) ** (-fit["xi"]) - 1))
    return out


def loss_not_return(returns, fit, u):
    out = quantile(returns, fit, u)
    tail = np.asarray(u) < fit["n_exceed"] / fit["n"]
    out[tail] = -out[tail]
    return out


def wrong_sign(returns, fit, u):
    flipped = dict(fit)
    flipped["xi"] = -fit["xi"]
    return quantile(returns, flipped, u)


REF = {n: reference(SLEEVES[n]) for n in NAMES}


def fitted(s, returns, label, **kwargs):
    got = s.call("fit_tail", returns, **kwargs)
    expect.true(isinstance(got, dict) and KEYS <= set(got), f"`fit_tail({label})` should return a dict with at least {sorted(KEYS)}, but it returned {short(got)}.")
    return got


def agree(got, want, label):
    expect.close(got["threshold"], want["threshold"], kind="closed_form", what=f'fit_tail({label})["threshold"]')
    expect.equal(int(got["n_exceed"]), want["n_exceed"], what=f'fit_tail({label})["n_exceed"]')
    expect.equal(int(got["n"]), want["n"], what=f'fit_tail({label})["n"]')
    # An optimiser's own error is allowed for: scipy's genpareto.fit (floc=0) and a default Nelder-Mead land within
    # about 5e-5 of the maximum in the shape and 1e-4 relative in the scale, and 2e-7 below it in log L.
    expect.close(got["xi"], want["xi"], tol=3e-4, what=f'fit_tail({label})["xi"]')
    expect.close(got["sigma"], want["sigma"], rel=1e-3, what=f'fit_tail({label})["sigma"]')
    expect.close(got["loglik"], want["loglik"], tol=1e-6, what=f'fit_tail({label})["loglik"]')
    expect.close(got["loglik_exponential"], want["loglik_exponential"], rel=1e-9, what=f'fit_tail({label})["loglik_exponential"]')
    expect.close(got["se_xi"], want["se_xi"], rel=1e-3, what=f'fit_tail({label})["se_xi"]')


@check("Every sleeve's tail at the committee's 10%", concept="stat.peaks_over_threshold",
       feedback="Losses are minus the returns; the threshold is their 90% quantile; the exceedances are the losses "
       "strictly above it, minus the threshold. Fit by maximum likelihood with tight tolerances, and take the standard "
       "error of the shape from the inverse of the observed information.")
def sleeves(s):
    for n in NAMES:
        agree(fitted(s, SLEEVES[n], f"{n} returns"), REF[n], f"{n} returns")


@check("The exponential tail, for comparison", concept="stat.model_comparison",
       feedback="With xi = 0 the GPD is an exponential whose maximum likelihood scale is the mean exceedance; its "
       "maximised log-likelihood is -N log(mean) - N.")
def exponential(s):
    got = fitted(s, SLEEVES["Energy"], "Energy returns")
    expect.close(got["loglik_exponential"], REF["Energy"]["loglik_exponential"], rel=1e-9, what='fit_tail(Energy returns)["loglik_exponential"]')


@check("Another tail fraction", category="edge", concept="stat.tail_index",
       feedback="The tail fraction sets the threshold: the losses' (1 - tail_fraction) quantile. Use the argument you are given.")
def fraction(s):
    agree(fitted(s, SLEEVES["Technology"], "Technology returns, tail_fraction=0.05", tail_fraction=0.05),
          reference(SLEEVES["Technology"], 0.05), "Technology returns, tail_fraction=0.05")


@check("The marginal: data in the body, the fitted tail beyond", concept="stat.peaks_over_threshold",
       feedback="For u below n_exceed / n return minus the GPD loss at that tail probability; elsewhere the empirical "
       "quantile of the returns. The result is a return, negative in the tail.")
def marginal(s):
    x = SLEEVES["Technology"].to_numpy()
    fit = REF["Technology"]
    u = np.array([0.0001, 0.001, 0.01, 0.05, 0.0999, 0.2, 0.5, 0.95])
    got = s.call("marginal_quantile", x, fit, u)
    expect.true(isinstance(got, np.ndarray) and got.shape == u.shape, f"`marginal_quantile(technology, fit, u)` should return an array of {len(u)} values, but it returned {short(got)}.")
    want = quantile(x, fit, u)
    for i in range(len(u)):
        expect.close(got[i], want[i], rel=1e-9, tol=1e-12, what=f"marginal_quantile(technology, fit, u)[{i}] (u = {u[i]})")


@check("Your tests pass on a correct marginal_quantile", concept="se.unit_tests",
       feedback="Each test's assertions must hold for a correct function. Work the expected values out by hand from a fit "
       "dict you choose, rather than from your own function's output.")
def tests_pass(s):
    tests = s.tests()
    expect.true(len(tests) >= 2, f"Write at least two `test_` functions; I found {len(tests)}.")
    failed = [(name, message) for name, ok, message in s.run_tests({"marginal_quantile": quantile}) if not ok]
    expect.true(not failed, f"`{failed[0][0]}` fails against a correct `marginal_quantile` ({failed[0][1]})." if failed else "")


@check("Your tests catch a loss where a return belongs", concept="se.unit_tests",
       feedback="Assert that a tail quantile is negative, or equal to a value you worked out, so that a function returning "
       "the positive loss fails.")
def catches_loss(s):
    s.expect_tests_catch("marginal_quantile", loss_not_return, "returns the tail's loss instead of the return")


@check("Your tests catch the wrong sign of the shape", concept="stat.block_maxima",
       feedback="Assert on a tail value you computed by hand with a non-zero shape: with the sign of xi flipped, the tail "
       "quantile changes.")
def catches_sign(s):
    s.expect_tests_catch("marginal_quantile", wrong_sign, "uses minus the shape, as scipy's genextreme would")


@check("FINDINGS: five tails", concept="stat.model_comparison",
       feedback="Shapes from the five fits at 10%; the likelihood ratio is twice the GPD's gain over the exponential, on one "
       "degree of freedom; a rejection is a p-value below 0.05.")
def findings(s):
    found = s.findings(FIELDS)
    xis = [REF[n]["xi"] for n in NAMES]
    expect.close(found["xi_min"], min(xis), tol=3e-4, what='FINDINGS["xi_min"]')
    expect.close(found["xi_max"], max(xis), tol=3e-4, what='FINDINGS["xi_max"]')
    t = REF["Technology"]
    expect.close(found["xi_technology"], t["xi"], tol=3e-4, what='FINDINGS["xi_technology"]')
    expect.close(found["se_xi_technology"], t["se_xi"], rel=1e-3, what='FINDINGS["se_xi_technology"]')
    lr = 2 * (t["loglik"] - t["loglik_exponential"])
    expect.close(found["lr_technology"], lr, tol=2e-6, what='FINDINGS["lr_technology"]')
    expect.close(found["p_technology"], stats.chi2.sf(lr, 1), rel=1e-4, what='FINDINGS["p_technology"]')
    rejections = sum(stats.chi2.sf(2 * (REF[n]["loglik"] - REF[n]["loglik_exponential"]), 1) < 0.05 for n in NAMES)
    expect.equal(int(found["rejections"]), int(rejections), what='FINDINGS["rejections"]')


@check("Hidden check", hidden=True, category="correctness", concept="stat.tail_index",
       feedback="On hidden returns with a known fat tail, the fitted marginal's far-tail quantile was wrong. The tail "
       "probability is n_exceed / n, the loss uses the threshold of the losses, and the return is minus that loss.")
def known(s):
    x = stats.t.rvs(4, size=20_000, random_state=np.random.default_rng(20261291)) * 0.01
    fit = fitted(s, x, "hidden returns")
    got = s.call("marginal_quantile", x, fit, np.array([0.001]))[0]
    expect.true(abs(got - stats.t.ppf(0.001, 4) * 0.01) < 0.012, "The far-tail quantile should be near the distribution's own.")


@check("Hidden check", hidden=True, category="edge", concept="stat.peaks_over_threshold",
       feedback="A hidden case passes the returns as a plain list with a wider tail fraction. Convert to an array, and "
       "use the fraction you are given.")
def as_list(s):
    x = SLEEVES["Utilities"]
    agree(fitted(s, x.tolist(), "a list of returns, tail_fraction=0.15", tail_fraction=0.15), reference(x, 0.15), "a list of returns, tail_fraction=0.15")
