import numpy as np
import pandas as pd
from scipy import optimize, stats

from qcheck import check, expect, short

_p = pd.read_csv("prices.csv", parse_dates=["date"])
_losses = -_p.pivot(index="date", columns="ticker", values="close").pct_change().dropna()
EXC = {}
for _t in _losses.columns:
    _u = np.quantile(_losses[_t], 0.95)
    EXC[_t] = (_losses[_t][_losses[_t] > _u] - _u).to_numpy()
FIELDS = {"xi_min": "number", "xi_max": "number", "xi_pooled": "number", "lr_statistic": "number", "p_value": "number",
          "tails_differ": "bool", "n_outlying": "number", "expected_by_chance": "number", "advice": "text"}


def nll(xi, sigma, y):
    if sigma <= 0 or np.any(1 + xi * y / sigma <= 0):
        return np.inf
    return len(y) * np.log(sigma) + (1 + 1 / xi) * np.log1p(xi * y / sigma).sum()


def scale_root(xi, y):
    """Independent route for one share: the root of the score in sigma, sigma = (1 + xi) mean(y / z)."""
    def score(s):
        z = 1 + xi * y / s
        return len(y) / s - (xi + 1) / s**2 * (y / z).sum()
    low = -xi * y.max() * (1 + 1e-12) if xi < 0 else y.mean() * 1e-4
    return optimize.brentq(score, low + 1e-15, y.mean() * 1e4, xtol=1e-15, rtol=1e-14)


def reference(exc):
    data = {t: np.asarray(y, dtype=float) for t, y in exc.items()}
    prof = lambda xi: sum(nll(xi, scale_root(xi, y), y) for y in data.values())
    xi = optimize.minimize_scalar(prof, bounds=(-0.49, 1.5), method="bounded", options={"xatol": 1e-12}).x
    return {"xi": xi, "sigmas": {t: scale_root(xi, y) for t, y in data.items()}, "loglik": -prof(xi)}


def separate(y):
    c, _, scale = stats.genpareto.fit(y, floc=0)
    r = optimize.minimize(lambda p: nll(p[0], p[1], y), [c, scale], method="Nelder-Mead",
                          options={"xatol": 1e-13, "fatol": 1e-13, "maxiter": 20000})
    p = r.x

    def grad(q):
        x, s = q
        z = 1 + x * y / s
        return np.array([-np.log(z).sum() / x**2 + (1 + 1 / x) * (y / s / z).sum(), len(y) / s - (x + 1) / s**2 * (y / z).sum()])

    H = np.column_stack([(grad(p + e) - grad(p - e)) / (2 * e.sum()) for e in np.diag(1e-6 * np.maximum(np.abs(p), 1e-3))])
    return p[0], np.sqrt(np.linalg.inv((H + H.T) / 2)[0, 0]), -r.fun


REF = reference(EXC)
SEP = {t: separate(y) for t, y in EXC.items()}


def simulated(seed, k=20, n=80, xi=0.15):
    rng = np.random.default_rng(seed)
    return {f"S{j:02d}": stats.genpareto.rvs(xi, scale=0.004 * (1 + j / 5), size=n, random_state=rng) for j in range(k)}


def pooled(s, exc, label):
    got = s.call("pooled_shape", exc)
    expect.true(isinstance(got, dict) and {"xi", "sigmas", "loglik"} <= set(got),
                f"`pooled_shape({label})` should return a dict with \"xi\", \"sigmas\" and \"loglik\", but it returned {short(got)}.")
    expect.true(isinstance(got["sigmas"], dict) and set(got["sigmas"]) == set(exc),
                f'`pooled_shape({label})["sigmas"]` should map every ticker to its scale.')
    return got


def agree(got, want, label, tickers=None):
    expect.close(got["xi"], want["xi"], rel=1e-4, tol=1e-6, what=f'pooled_shape({label})["xi"]')
    expect.close(got["loglik"], want["loglik"], tol=1e-5, what=f'pooled_shape({label})["loglik"]')
    for t in tickers or list(want["sigmas"])[:3]:
        expect.close(got["sigmas"][t], want["sigmas"][t], rel=1e-4, what=f'pooled_shape({label})["sigmas"]["{t}"]')


@check("One shape and twenty scales, on simulated shares", concept="stat.tail_index",
       feedback="Maximise the sum of the shares' log-likelihoods over one common shape and one scale per share. For a "
       "given shape each share's best scale is a one-dimensional problem; the common shape maximises the total.")
def simulated_shares(s):
    exc = simulated(20261251)
    agree(pooled(s, exc, "20 simulated shares"), reference(exc), "20 simulated shares", ["S00", "S07", "S19"])


@check("The sixty shares' common shape", concept="stat.peaks_over_threshold",
       feedback="Each share's exceedances over its own 95% quantile, one shape for all of them and a scale for each.")
def real_shares(s):
    agree(pooled(s, EXC, "the sixty shares"), REF, "the sixty shares", ["AMM", "WRH", "CFA"])


@check("Rescaling one share moves only its scale", category="edge", concept="stat.tail_index",
       feedback="The shape is free of units: multiplying one share's exceedances by ten multiplies its scale by ten and "
       "leaves the common shape and the other scales where they were.")
def rescaled(s):
    exc = simulated(20261252, k=6)
    base = pooled(s, exc, "six simulated shares")
    exc = dict(exc)
    exc["S03"] = exc["S03"] * 10
    moved = pooled(s, exc, "the same with one share times ten")
    expect.close(moved["xi"], base["xi"], rel=1e-4, tol=1e-6, what='pooled_shape(one share times ten)["xi"]')
    expect.close(moved["sigmas"]["S03"], 10 * base["sigmas"]["S03"], rel=1e-4, what='pooled_shape(one share times ten)["sigmas"]["S03"]')


@check("FINDINGS: sixty tails or one", concept="stat.mle",
       feedback="Fit each share on its own for the range of shapes and their standard errors (observed information); "
       "the likelihood ratio compares the sum of the sixty separate maxima with the pooled maximum, on 59 degrees of "
       "freedom. Expected outliers are 5% of sixty.")
def findings(s):
    found = s.findings(FIELDS)
    shapes = np.array([v[0] for v in SEP.values()])
    errors = np.array([v[1] for v in SEP.values()])
    lr = 2 * (sum(v[2] for v in SEP.values()) - REF["loglik"])
    # the separate fits' accuracy is not specified: scipy's genpareto.fit alone is within 1e-4 (relative) of the
    # maximum for CFA and WRH, so allow 1e-3
    expect.close(found["xi_min"], shapes.min(), rel=1e-3, what='FINDINGS["xi_min"]')
    expect.close(found["xi_max"], shapes.max(), rel=1e-3, what='FINDINGS["xi_max"]')
    expect.close(found["xi_pooled"], REF["xi"], rel=1e-4, what='FINDINGS["xi_pooled"]')
    expect.close(found["lr_statistic"], lr, tol=1e-3, what='FINDINGS["lr_statistic"]')
    expect.close(found["p_value"], stats.chi2.sf(lr, 59), tol=1e-4, what='FINDINGS["p_value"]')
    expect.true(not bool(found["tails_differ"]), '`FINDINGS["tails_differ"]`: does a p-value of about 0.69 reject a common shape?')
    expect.equal(int(found["n_outlying"]), int((np.abs(shapes - REF["xi"]) / errors > 1.96).sum()), what='FINDINGS["n_outlying"]')
    expect.close(found["expected_by_chance"], 3.0, tol=1e-9, what='FINDINGS["expected_by_chance"]')


@check("Nothing passed in is changed", category="quality", concept="stat.tail_index",
       feedback="Work on new arrays; never rescale, sort or replace the caller's exceedances.")
def no_mutation(s):
    exc = simulated(20261253, k=4)
    s.expect_no_mutation("pooled_shape", {t: y.copy() for t, y in exc.items()})


@check("Hidden check", hidden=True, category="edge", concept="stat.tail_index",
       feedback="A hidden set of shares has a negative common shape, so each share's tail has an end point. For a "
       "negative shape a share's scale must stay above -xi times its largest exceedance, or the likelihood is zero.")
def bounded(s):
    exc = simulated(20261254, k=8, n=120, xi=-0.25)
    agree(pooled(s, exc, "hidden shares"), reference(exc), "hidden shares", ["S00", "S05"])


@check("Hidden check", hidden=True, category="correctness", concept="stat.mle",
       feedback="A hidden pair of shares with very different scales and sample sizes was fitted wrongly. The common shape "
       "maximises the total log-likelihood, in which a share with more exceedances carries more weight; averaging the "
       "separate shapes is not the same thing.")
def unequal(s):
    rng = np.random.default_rng(20261255)
    exc = {"BIG": stats.genpareto.rvs(0.3, scale=0.02, size=400, random_state=rng),
           "SMALL": stats.genpareto.rvs(0.3, scale=0.002, size=25, random_state=rng)}
    agree(pooled(s, exc, "two hidden shares"), reference(exc), "two hidden shares", ["BIG", "SMALL"])
