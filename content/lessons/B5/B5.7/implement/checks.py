import numpy as np
import pandas as pd
from scipy import optimize, stats

from qcheck import check, expect, short

_feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
AMM = _feed.pivot(index="date", columns="ticker", values="close")["AMM"].pct_change(fill_method=None).dropna().to_numpy()
_p = pd.read_csv("prices.csv", parse_dates=["date"])
ALL = _p.pivot(index="date", columns="ticker", values="close").pct_change().dropna().to_numpy()
RECENT = ALL[-40:]


def mad(x):
    return 1.4826 * stats.median_abs_deviation(np.asarray(x, dtype=float))


def huber(x, k=1.345):
    """Independent route: the root of the estimating equation, by bracketing (the sum of psi falls as mu rises)."""
    x = np.asarray(x, dtype=float)
    s = mad(x)
    psi_sum = lambda mu: np.clip((x - mu) / s, -k, k).sum()
    return optimize.brentq(psi_sum, x.min() - s, x.max() + s, xtol=1e-14 * s), s


def ledoit_wolf(X):
    """Independent route for the noise term: sum_t ||x x' - S||^2 = sum_t (x'x)^2 - n ||S||^2."""
    X = np.asarray(X, dtype=float)
    n, p = X.shape
    Xc = X - X.mean(axis=0)
    S = np.cov(X, rowvar=False, ddof=0)
    m = np.trace(S) / p
    d2 = np.sum((S - m * np.eye(p)) ** 2) / p
    b2bar = (np.sum(np.einsum("ij,ij->i", Xc, Xc) ** 2) - n * np.sum(S**2)) / (n**2 * p)
    delta = min(b2bar, d2) / d2
    return delta * m * np.eye(p) + (1 - delta) * S, delta


def shrunk(s, X, label):
    got = s.call("ledoit_wolf", X)
    expect.true(isinstance(got, tuple) and len(got) == 2,
                f"`ledoit_wolf({label})` should return a tuple (covariance, shrinkage), but it returned {short(got)}.")
    cov, delta = got
    p = np.asarray(X).shape[1]
    expect.true(isinstance(cov, np.ndarray) and cov.shape == (p, p),
                f"`ledoit_wolf({label})[0]` should be a ({p}, {p}) NumPy array, but it is {short(cov)}.")
    return cov, delta


@check("The MAD, scaled", concept="ds.robust_summaries",
       feedback="1.4826 times the median of the absolute deviations from the median: two medians, not a mean.")
def mad_check(s):
    expect.close(s.call("mad_scale", AMM), mad(AMM), kind="closed_form", what="mad_scale(amm_feed_returns)")
    expect.close(s.call("mad_scale", [2.0, 4.0, 5.0, 7.0, 90.0]), 2.9652, kind="closed_form", what="mad_scale([2.0, 4.0, 5.0, 7.0, 90.0])")
    expect.close(s.call("mad_scale", [1.0, 2.0, 4.0, 8.0]), mad([1.0, 2.0, 4.0, 8.0]), kind="closed_form", what="mad_scale([1.0, 2.0, 4.0, 8.0])")


@check("Huber's estimate for AMM on the feed", concept="stat.robust_estimators",
       feedback="The estimate solves sum(clip((x - mu) / s, -k, k)) = 0 with s the MAD, held fixed. Iterate the "
       "weighted mean from the median until it moves by less than a tiny fraction of s.")
def huber_amm(s):
    want, scale = huber(AMM)
    got = s.call("huber_location", AMM)
    expect.close(got, want, tol=1e-9 * scale, what="huber_location(amm_feed_returns)")


@check("k spans the mean and the median", category="edge", concept="stat.robust_estimators",
       feedback="k is the cap on each observation's pull, in units of s. With k larger than every |x - mu| / s nothing is "
       "capped and the estimate is the mean; use the k you are given rather than 1.345.")
def k_range(s):
    expect.close(s.call("huber_location", AMM, k=1000.0), AMM.mean(), kind="closed_form", what="huber_location(amm_feed_returns, k=1000.0)")
    want, scale = huber(AMM, k=0.5)
    expect.close(s.call("huber_location", AMM, k=0.5), want, tol=1e-9 * scale, what="huber_location(amm_feed_returns, k=0.5)")


@check("One bad value has bounded influence", concept="stat.breakdown_point",
       feedback="Replacing one ordinary value by an absurd one moves the mean without limit; a Huber estimate with the MAD "
       "scale can move by at most a bounded amount, because no observation pulls with more than k.")
def bounded(s):
    good = np.array([0.004, -0.006, 0.012, 0.001, -0.003, 0.008, -0.010, 0.002, 0.005, -0.001])
    bad = good.copy()
    bad[3] = 1_000_000.0
    want, scale = huber(bad)
    got = s.call("huber_location", bad)
    expect.close(got, want, tol=1e-9 * scale, what="huber_location(ten returns, one of them 1,000,000)")
    expect.true(abs(got - huber(good)[0]) < 0.01, "One bad value should not move a Huber estimate by more than a fraction of a percent here.")


@check("Nearly half the data can be bad", category="edge", concept="stat.breakdown_point",
       feedback="With the scale fixed at the MAD, a Huber estimate stays among the good values until about half the "
       "data is bad. Check that the scale is the MAD of the data, not its standard deviation.")
def breakdown(s):
    rng = np.random.default_rng(20261221)
    x = rng.normal(0.0005, 0.01, 100)
    x[:45] = 5.0 + rng.normal(0, 0.01, 45)
    want, scale = huber(x)
    got = s.call("huber_location", x)
    expect.close(got, want, tol=1e-9 * scale, what="huber_location(100 returns, 45 of them about 5.0)")
    expect.true(got < 0.1, f"With 45 of 100 values bad, the estimate should stay near the 55 good ones, but it is {got:.4f}.")


@check("Ledoit-Wolf on 40 days of 60 shares", concept="stat.robust_covariance",
       feedback="Demean, take S on n, m = trace(S) / p, d2 = sum((S - m I)^2) / p, and the noise term b2bar from the sum "
       "over days of sum((x x' - S)^2), divided by n^2 p. The shrinkage is min(b2bar, d2) / d2.")
def lw_recent(s):
    cov, delta = shrunk(s, RECENT, "last 40 days")
    want, want_delta = ledoit_wolf(RECENT)
    expect.close(delta, want_delta, rel=1e-9, what="ledoit_wolf(last 40 days)[1]")
    expect.true(np.allclose(cov, want, rtol=1e-9, atol=1e-15), "`ledoit_wolf(last 40 days)[0]` is not delta m I + (1 - delta) S.")
    expect.close(np.linalg.cond(cov), np.linalg.cond(want), rel=1e-6, what="np.linalg.cond(ledoit_wolf(last 40 days)[0])")


@check("Long histories are barely shrunk; the trace is kept", concept="la.covariance_matrix",
       feedback="With 781 days the noise term is small and the shrinkage near zero. Because the target has the same "
       "average variance, the trace of the estimate always equals the trace of S on n.")
def lw_full(s):
    cov, delta = shrunk(s, ALL, "all 781 days")
    want, want_delta = ledoit_wolf(ALL)
    expect.close(delta, want_delta, rel=1e-9, what="ledoit_wolf(all 781 days)[1]")
    expect.close(np.trace(cov), np.trace(np.cov(ALL, rowvar=False, ddof=0)), rel=1e-9, what="np.trace(ledoit_wolf(all 781 days)[0])")
    expect.true(np.allclose(cov, cov.T), "The estimate should be symmetric.")


@check("Full shrinkage when the noise exceeds the signal", category="edge", concept="stat.shrinkage",
       feedback="When b2bar is larger than d2 the intensity is capped at 1, and the estimate is exactly m times the "
       "identity: min(b2bar, d2) / d2, never more than 1.")
def lw_clip(s):
    X = np.random.default_rng(20261220).normal(0, 0.01, (6, 4))
    cov, delta = shrunk(s, X, "six days of four assets")
    want, _ = ledoit_wolf(X)
    expect.close(delta, 1.0, kind="closed_form", what="ledoit_wolf(six days of four assets)[1]")
    expect.true(np.allclose(cov, want, rtol=1e-9, atol=1e-15), "With full shrinkage the estimate is the average variance times the identity.")


@check("Lists are accepted and nothing is changed", category="quality", concept="stat.robust_estimators",
       feedback="Convert the inputs into new float arrays; never sort, demean or overwrite the caller's data in place.")
def inputs(s):
    s.call("huber_location", [0.01, -0.02, 0.005, 0.0, 0.03])
    shrunk(s, RECENT.tolist(), "a list of lists")
    s.expect_no_mutation("huber_location", AMM.copy())
    s.expect_no_mutation("mad_scale", AMM.copy())
    s.expect_no_mutation("ledoit_wolf", RECENT.copy())


@check("Already isotropic covariance needs no shrinkage", category="edge", concept="stat.robust_covariance",
       feedback="If S already equals the scaled-identity target then d squared is zero. Return S with zero shrinkage, "
       "rather than dividing zero by zero.")
def isotropic(s):
    columns = np.array([[1.0, 1.0], [-1.0, -1.0], [1.0, -1.0], [-1.0, 1.0]])
    cov, delta = shrunk(s, columns, "an isotropic sample")
    expect.close(delta, 0.0, tol=0.0, what="ledoit_wolf(an isotropic sample)[1]")
    expect.true(np.allclose(cov, np.eye(2), rtol=1e-12, atol=1e-12),
                "ledoit_wolf(an isotropic sample)[0] should equal the identity sample covariance.")
