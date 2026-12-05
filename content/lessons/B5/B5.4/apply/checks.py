import math

import numpy as np
import pandas as pd
from scipy import optimize, stats

from qcheck import check, expect, short

TABLE = pd.read_csv("review_table.csv").set_index("manager")
Y, S = TABLE["alpha"].to_numpy(), TABLE["alpha_se"].to_numpy()
KEYS = {"mu", "tau", "loglik", "weights", "means", "sds"}
NAMES = tuple(TABLE.index)
FIELDS = {"mu": "number", "tau": "number", "top_by_raw": NAMES, "top_by_pooled": NAMES, "shearwater_raw": "number",
          "shearwater_pooled": "number", "greenshank_pooled": "number", "shearwater_prob_positive": "number",
          "raw_spread": "number", "pooled_spread": "number", "explanation": "text"}


def marginal(y, s, mu, tau):
    v = s**2 + tau**2
    return float(np.sum(stats.norm.logpdf(y, mu, np.sqrt(v))))


def reference(y, s):
    """Nelder-Mead over (mu, tau) jointly, tau entering as its square so that it can reach zero, polished."""
    y, s = np.asarray(y, float), np.asarray(s, float)
    f = lambda p: -marginal(y, s, p[0], abs(p[1]))
    best = None
    for t0 in (0.0, 0.5 * y.std(), 2 * y.std()):
        res = optimize.minimize(f, [np.average(y, weights=1 / s**2), t0], method="Nelder-Mead",
                                options={"xatol": 1e-12, "fatol": 1e-14, "maxiter": 20000})
        if best is None or res.fun < best.fun:
            best = res
    mu, tau = best.x[0], abs(best.x[1])
    # curvature of the profile likelihood in tau, for a scale on which to judge closeness
    def prof(t):
        v = s**2 + t**2
        m = np.sum(y / v) / np.sum(1 / v)
        return marginal(y, s, m, t)
    h = max(1e-4, 0.01 * tau)
    curv = -(prof(tau + h) - 2 * prof(tau) + prof(max(tau - h, 0.0))) / h**2 if tau > h else None
    return mu, tau, -best.fun, (1 / math.sqrt(curv) if curv and curv > 0 else None)


def fitted(s, y, se, label):
    got = s.call("partial_pooling", y, se)
    expect.true(isinstance(got, dict) and KEYS <= set(got),
                f"`partial_pooling({label})` should return a dict with the keys {sorted(KEYS)}, but it returned {short(got)}.")
    for key in ("weights", "means", "sds"):
        values = np.asarray(got[key], dtype=float).ravel()
        expect.true(values.shape == (len(y),), f'`partial_pooling({label})["{key}"]` should hold {len(y)} values, one per record, in order.')
    return got


def mu_ok(mu, m, v, what):
    """mu within a twentieth of its standard error, sqrt(1 / sum(1 / v)), of the precision-weighted mean m at the
    player's tau: the maximum over mu for that tau."""
    se_mu = math.sqrt(1 / np.sum(1 / v))
    expect.true(np.isfinite(mu) and abs(mu - m) <= 0.05 * se_mu,
                f"`{what}` is {mu:.6g}; at your tau the marginal likelihood peaks at mu = {m:.6g}, the precision-weighted "
                f"mean, and yours is more than a twentieth of its standard error ({se_mu:.3g}) away.")


def agree(s, y, se, label):
    y, se = np.asarray(y, float), np.asarray(se, float)
    got = fitted(s, y, se, label)
    mu, tau, ll, tau_se = reference(y, se)
    t = float(got["tau"])
    expect.true(t >= 0, f'`partial_pooling({label})["tau"]` is {t}: a standard deviation cannot be negative.')
    expect.close(got["loglik"], ll, kind="numerical", what=f'partial_pooling({label})["loglik"], the maximised marginal log-likelihood')
    if tau_se:
        expect.true(abs(t - tau) <= 0.05 * tau_se,
                    f'`partial_pooling({label})["tau"]` is {t:.6g}; the maximum is at {tau:.6g}. The optimiser stopped short.')
    else:
        expect.close(t, tau, tol=1e-4, what=f'partial_pooling({label})["tau"]')
    # mu is the maximum at the player's own tau, to within an optimiser's precision (a joint search over mu and tau
    # is as sound as profiling); everything else must follow exactly from the player's own mu and tau
    v = se**2 + t**2
    m = np.sum(y / v) / np.sum(1 / v)
    w = se**2 / v
    mu_p = float(got["mu"])
    mu_ok(mu_p, m, v, f'partial_pooling({label})["mu"]')
    expect.true(np.allclose(np.asarray(got["weights"], float), w, rtol=1e-9, atol=1e-12),
                f'`partial_pooling({label})["weights"]` should be se^2 / (se^2 + tau^2) for each record.')
    expect.true(np.allclose(np.asarray(got["means"], float), w * mu_p + (1 - w) * y, rtol=1e-9, atol=1e-12),
                f'`partial_pooling({label})["means"]` should be weight x mu + (1 - weight) x estimate for each record.')
    expect.true(np.allclose(np.asarray(got["sds"], float), np.sqrt(se**2 * t**2 / v), rtol=1e-9, atol=1e-12),
                f'`partial_pooling({label})["sds"]` should be sqrt(1 / (1 / se^2 + 1 / tau^2)), the posterior standard deviation given mu and tau.')
    return got


def simulated_group(seed, n=40, tau=0.015):
    rng = np.random.default_rng(seed)
    se = rng.uniform(0.005, 0.05, n)
    return 0.004 + tau * rng.standard_normal(n) + se * rng.standard_normal(n), se


@check("The twenty managers", concept="stat.hierarchical_models",
       feedback="Integrate out each manager's true alpha: each record is N(mu, se^2 + tau^2). Maximise that marginal "
       "log-likelihood over mu and tau >= 0; for a given tau the best mu is the precision-weighted mean, so a "
       "one-dimensional search over tau is enough. Then pool each record with weight se^2 / (se^2 + tau^2) on mu.")
def twenty(s):
    agree(s, Y, S, "alphas, standard errors")


@check("Complete pooling when the records agree", category="edge", concept="stat.hierarchical_models",
       feedback="When the records are no more spread out than their own standard errors explain, the marginal likelihood "
       "is highest at tau = 0, the edge of the allowed range. Every weight is then one, every estimate is the group mean, "
       "and the posterior standard deviations are zero. Search tau over [0, upper], including zero itself.")
def complete(s):
    y = np.array([0.010, 0.012, 0.009, 0.011, 0.0105])
    se = np.array([0.010, 0.015, 0.012, 0.020, 0.011])
    got = agree(s, y, se, "five records that agree")
    expect.close(got["tau"], 0.0, tol=1e-4, what='partial_pooling(five records that agree)["tau"]')


@check("Little pooling when the population is wide", category="edge", concept="stat.shrinkage",
       feedback="When the true alphas differ far more than the records' noise, tau is large and each weight on the group "
       "is small: precise records keep almost all of their own estimate.")
def wide(s):
    y = np.array([-0.10, 0.05, 0.20, -0.02, 0.12, 0.30])
    se = np.full(6, 0.01)
    got = agree(s, y, se, "six widely spread precise records")
    expect.true(np.all(np.asarray(got["weights"], float) < 0.01), "Every weight on the group should be tiny here.")


@check("Lists and Series are accepted and nothing is changed", category="quality", concept="stat.hierarchical_models",
       feedback="Convert inputs into new float arrays; never overwrite the caller's table.")
def inputs(s):
    fitted(s, list(Y), list(S), "lists")
    s.expect_no_mutation("partial_pooling", TABLE["alpha"].copy(), TABLE["alpha_se"].copy())


@check("FINDINGS: raw records against pooled ones", concept="stat.shrinkage",
       feedback="Use partial_pooling on review_table.csv. The top fund by raw record has the highest alpha; by the pooled "
       "estimates, the highest posterior mean. Shearwater's probability of a positive alpha comes from its pooled mean "
       "and posterior standard deviation; spreads are standard deviations with ddof=1.")
def findings(s):
    found = s.findings(FIELDS)
    mu, tau, _, tau_se = reference(Y, S)
    t = float(found["tau"])
    expect.true(abs(t - tau) <= 0.05 * tau_se, f'FINDINGS["tau"] is {t:.6g}; the maximum is at {tau:.6g}.')
    # mu must be the maximum at the reported tau; every other figure must follow, exactly, from the reported mu and tau
    v = S**2 + t**2
    m = np.sum(Y / v) / np.sum(1 / v)
    mu_p = float(found["mu"])
    mu_ok(mu_p, m, v, 'FINDINGS["mu"]')
    w = S**2 / v
    pooled = w * mu_p + (1 - w) * Y
    sds = np.sqrt(S**2 * t**2 / v)
    names = list(TABLE.index)
    j = names.index("Shearwater Global Growth")
    g = names.index("Greenshank Equity Income")
    expect.equal(found["top_by_raw"], names[int(np.argmax(Y))], what='FINDINGS["top_by_raw"]')
    expect.equal(found["top_by_pooled"], names[int(np.argmax(pooled))], what='FINDINGS["top_by_pooled"]')
    expect.close(found["shearwater_raw"], Y[j], kind="closed_form", what='FINDINGS["shearwater_raw"]')
    expect.close(found["shearwater_pooled"], pooled[j], kind="closed_form", what='FINDINGS["shearwater_pooled"]')
    expect.close(found["greenshank_pooled"], pooled[g], kind="closed_form", what='FINDINGS["greenshank_pooled"]')
    expect.close(found["shearwater_prob_positive"], stats.norm.sf(0, pooled[j], sds[j]), kind="closed_form",
                 what='FINDINGS["shearwater_prob_positive"]')
    expect.close(found["raw_spread"], Y.std(ddof=1), kind="closed_form", what='FINDINGS["raw_spread"]')
    expect.close(found["pooled_spread"], pooled.std(ddof=1), kind="closed_form", what='FINDINGS["pooled_spread"]')


@check("Hidden check", hidden=True, category="correctness", concept="stat.hierarchical_models",
       feedback="A hidden case pools a larger group of simulated managers with known population spread. The same marginal "
       "likelihood, maximised over mu and tau, must reproduce the reference there.")
def larger(s):
    y, se = simulated_group(20261254)
    agree(s, y, se, "forty simulated managers")


@check("Hidden check", hidden=True, category="edge", concept="stat.likelihood",
       feedback="A hidden case gives the records in another order and in other units (percentages). The estimate of tau "
       "scales with the units, and every output stays in the order of the input.")
def order_units(s):
    y, se = simulated_group(20261255, n=15, tau=0.02)
    order = np.argsort(-y)
    agree(s, 100 * y[order], 100 * se[order], "fifteen records, sorted, in per cent")
