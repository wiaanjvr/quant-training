import math

import numpy as np
import pandas as pd
from scipy import optimize, stats

from qcheck import check, expect, short

RETURNS = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna().to_numpy()
KEYS = {"rate", "rate_se", "shape", "shape_se", "scale", "loglik_exponential", "loglik_weibull", "lr", "p_value",
        "aic_exponential", "aic_weibull"}
FIELDS = {"exceedances": "number", "mean_gap": "number", "rate": "number", "rate_se": "number", "shape": "number",
          "shape_se": "number", "lr": "number", "p_value": "number", "clustered": "bool", "short_gap_share": "number",
          "short_gap_exponential": "number", "caveat": "text"}


def gaps_ref(returns, threshold):
    """A plain loop: remember the last exceedance and record the distance to each new one."""
    out, last = [], None
    for i, value in enumerate(returns):
        if value <= threshold:
            if last is not None:
                out.append(i - last)
            last = i
    return np.array(out, dtype=float)


def weibull_ref(t):
    """scipy's fit with the location fixed at zero, polished by Nelder-Mead on the logarithms."""
    c0, _, s0 = stats.weibull_min.fit(t, floc=0)
    f = lambda p: -stats.weibull_min.logpdf(t, math.exp(p[0]), 0, math.exp(p[1])).sum()
    res = optimize.minimize(f, [math.log(c0), math.log(s0)], method="Nelder-Mead",
                            options={"xatol": 1e-12, "fatol": 1e-12, "maxiter": 20000})
    theta = np.exp(res.x)
    g = lambda p: -stats.weibull_min.logpdf(t, p[0], 0, p[1]).sum()
    h = 3e-4 * theta
    H = np.empty((2, 2))
    for i in range(2):
        e = np.zeros(2)
        e[i] = h[i]
        H[i, i] = (g(theta + e) - 2 * g(theta) + g(theta - e)) / h[i] ** 2
    e, d = np.array([h[0], 0.0]), np.array([0.0, h[1]])
    H[0, 1] = H[1, 0] = (g(theta + e + d) - g(theta + e - d) - g(theta - e + d) + g(theta - e - d)) / (4 * h[0] * h[1])
    return theta, -res.fun, np.sqrt(np.diag(np.linalg.inv(H)))


def reference(t):
    t = np.asarray(t, dtype=float)
    n = len(t)
    rate = 1 / t.mean()
    lle = float(stats.expon.logpdf(t, scale=t.mean()).sum())
    theta, llw, se = weibull_ref(t)
    return {"rate": rate, "rate_se": rate / math.sqrt(n), "theta": theta, "se": se, "lle": lle, "llw": llw,
            "lr": 2 * (llw - lle)}


INDEX_GAPS = gaps_ref(RETURNS, -0.015)


def independent_gaps():
    days = np.random.default_rng(20261213).random(3000) < 0.06
    return np.diff(np.flatnonzero(days)).astype(float)


def clustered_gaps():
    rng = np.random.default_rng(20261214)
    state, out = False, []
    for _ in range(4000):
        state = rng.random() < (0.3 if state else 0.025)
        out.append(state)
    return np.diff(np.flatnonzero(out)).astype(float)


def tested(s, gaps, label):
    got = s.call("duration_test", gaps)
    expect.true(isinstance(got, dict) and KEYS <= set(got),
                f"`duration_test({label})` should return a dict with the keys {sorted(KEYS)}, but it returned {short(got)}.")
    return got


def agree(s, gaps, label):
    got = tested(s, gaps, label)
    ref = reference(gaps)
    for key in ("rate", "rate_se"):
        expect.close(got[key], ref[key], kind="closed_form", what=f'duration_test({label})["{key}"]')
    expect.close(got["loglik_exponential"], ref["lle"], kind="closed_form", what=f'duration_test({label})["loglik_exponential"]')
    expect.close(got["loglik_weibull"], ref["llw"], kind="numerical", what=f'duration_test({label})["loglik_weibull"]')
    for i, key in enumerate(("shape", "scale")):
        expect.true(abs(float(got[key]) - ref["theta"][i]) <= 0.1 * ref["se"][i],
                    f'`duration_test({label})["{key}"]` gave {float(got[key]):.6g}; the Weibull maximum is at '
                    f"{ref['theta'][i]:.6g}, more than a tenth of a standard error ({ref['se'][i]:.3g}) away.")
    expect.close(got["shape_se"], ref["se"][0], rel=1e-2, what=f'duration_test({label})["shape_se"]')
    expect.close(got["lr"], ref["lr"], tol=2e-3, what=f'duration_test({label})["lr"]')
    expect.close(got["p_value"], float(stats.chi2.sf(float(got["lr"]), 1)), kind="closed_form",
                 what=f'duration_test({label})["p_value"], from your own lr')
    expect.close(got["aic_exponential"], 2 - 2 * ref["lle"], kind="closed_form", what=f'duration_test({label})["aic_exponential"]')
    expect.close(got["aic_weibull"], 4 - 2 * float(got["loglik_weibull"]), kind="closed_form",
                 what=f'duration_test({label})["aic_weibull"]')
    return got


@check("exceedance_gaps: the index at -1.5%", concept="stat.likelihood",
       feedback="Find the positions of the days at or below the threshold, in date order, and take the differences "
       "between consecutive positions: a bad day followed by another the next day is a gap of 1.")
def index_gaps(s):
    got = s.call("exceedance_gaps", RETURNS.copy(), -0.015)
    values = np.asarray(got, dtype=float).ravel()
    expect.true(len(values) == len(INDEX_GAPS),
                f"`exceedance_gaps(returns, -0.015)` should give {len(INDEX_GAPS)} gaps, one fewer than the exceedances, "
                f"but gave {len(values)}.")
    expect.true(np.array_equal(values, INDEX_GAPS), f"`exceedance_gaps(returns, -0.015)` gave {short(got)}, which is not "
                f"the gaps between consecutive exceedances in order.")


@check("exceedance_gaps: at or below, consecutive days, and too few exceedances", category="edge", concept="stat.likelihood",
       feedback="A day exactly at the threshold counts. Two bad days in a row are a gap of 1. With one exceedance or none "
       "there is no gap at all: return an empty array, not an error.")
def gap_edges(s):
    toy = [0.0, -0.02, -0.015, 0.01, 0.0, -0.03, 0.005]
    got = np.asarray(s.call("exceedance_gaps", toy, -0.015), dtype=float).ravel()
    expect.true(np.array_equal(got, [1.0, 3.0]), f"`exceedance_gaps({toy}, -0.015)` should give [1, 3], but gave {short(got)}.")
    got = np.asarray(s.call("exceedance_gaps", [0.01, -0.04, 0.02], -0.015), dtype=float).ravel()
    expect.true(len(got) == 0, f"`exceedance_gaps([0.01, -0.04, 0.02], -0.015)` should give no gaps, but gave {short(got)}.")


@check("duration_test: the index's gaps", concept="stat.model_comparison",
       feedback="The exponential's rate is one over the mean gap. Fit the Weibull with location zero by maximising its "
       "log-likelihood over shape and scale; the shape's standard error comes from the inverse of the Hessian in (shape, "
       "scale). LR is twice the Weibull's gain, its p-value the chi-squared tail with one degree of freedom, and AIC is "
       "2k - 2 log L with k = 1 and 2.")
def index_test(s):
    agree(s, INDEX_GAPS.copy(), "index gaps")


@check("Lists are accepted and nothing is changed", category="quality", concept="stat.mle",
       feedback="Convert inputs into new float arrays; never sort or overwrite the caller's returns or gaps.")
def inputs(s):
    tested(s, [float(v) for v in INDEX_GAPS], "a list of gaps")
    s.expect_no_mutation("exceedance_gaps", RETURNS.copy(), -0.015)
    s.expect_no_mutation("duration_test", INDEX_GAPS.copy())


@check("FINDINGS: the index's bad days", concept="stat.fisher_information",
       feedback="Each figure must reproduce from the index's gaps at -0.015: the exceedance count is one more than the "
       "gaps, the short-gap share is the share of gaps of 5 or fewer, and the exponential's probability of a wait of at "
       "most 5 days is 1 - exp(-5 x rate). Clustering means the exponential is rejected with a shape below one.")
def findings(s):
    found = s.findings(FIELDS)
    ref = reference(INDEX_GAPS)
    expect.equal(int(found["exceedances"]), len(INDEX_GAPS) + 1, what='FINDINGS["exceedances"]')
    expect.close(found["mean_gap"], INDEX_GAPS.mean(), kind="closed_form", what='FINDINGS["mean_gap"]')
    expect.close(found["rate"], ref["rate"], kind="closed_form", what='FINDINGS["rate"]')
    expect.close(found["rate_se"], ref["rate_se"], kind="closed_form", what='FINDINGS["rate_se"]')
    expect.true(abs(float(found["shape"]) - ref["theta"][0]) <= 0.1 * ref["se"][0],
                f'FINDINGS["shape"] gave {found["shape"]}; the Weibull maximum is at {ref["theta"][0]:.4f}.')
    expect.close(found["shape_se"], ref["se"][0], rel=1e-2, what='FINDINGS["shape_se"]')
    expect.close(found["lr"], ref["lr"], tol=2e-3, what='FINDINGS["lr"]')
    expect.close(found["p_value"], float(stats.chi2.sf(ref["lr"], 1)), rel=1e-3, what='FINDINGS["p_value"]')
    expect.close(found["short_gap_share"], float((INDEX_GAPS <= 5).mean()), kind="closed_form", what='FINDINGS["short_gap_share"]')
    expect.close(found["short_gap_exponential"], 1 - math.exp(-5 * ref["rate"]), kind="closed_form",
                 what='FINDINGS["short_gap_exponential"]')
    expect.true(bool(found["clustered"]), 'FINDINGS["clustered"]: the exponential is rejected at 5% and the fitted shape is '
                "below one. What does that say about how the bad days arrive?")


@check("Hidden check", hidden=True, category="correctness", concept="stat.mle",
       feedback="A hidden case tests waits between independent bad days, where the Weibull's shape should be close to one "
       "and the likelihood ratio small. The fits must reproduce the reference there as well.")
def independent(s):
    agree(s, independent_gaps(), "waits between independent events")


@check("Hidden check", hidden=True, category="edge", concept="stat.fisher_information",
       feedback="A hidden case passes the same waits measured in hours instead of days. The shape and the likelihood ratio "
       "do not depend on the unit; the rate and scale change with it. A fit that starts from fixed numbers or takes "
       "fixed-size steps breaks when the unit changes.")
def units(s):
    agree(s, 7.5 * INDEX_GAPS, "the index's gaps in trading hours")


@check("Hidden check", hidden=True, category="correctness", concept="stat.model_comparison",
       feedback="A hidden case tests waits from a series whose bad days strongly cluster, with many gaps of one or two "
       "days and a few very long ones. The Weibull fit must find the small shape the data imply.")
def clustered(s):
    agree(s, clustered_gaps(), "waits from a strongly clustered series")
