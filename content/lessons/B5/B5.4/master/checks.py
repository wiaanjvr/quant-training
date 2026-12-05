import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

TABLE = pd.read_csv("review_table.csv").set_index("manager")
Y, S = TABLE["alpha"].to_numpy(), TABLE["alpha_se"].to_numpy()
NAMES = list(TABLE.index)
SW, GS = NAMES.index("Shearwater Global Growth"), NAMES.index("Greenshank Equity Income")
GRID = np.arange(0, 0.08 + 1e-12, 0.0005)
SCALES = {"sceptic": 0.005, "central": 0.02, "wide": 0.05}
FIELDS = {**{f"tau_mean_{k}": "number" for k in SCALES}, **{f"shearwater_{k}": "number" for k in SCALES},
          **{f"greenshank_{k}": "number" for k in SCALES}, "leader_robust": "bool", "ppc_best_record": "number",
          "model_fits_best_record": "bool", "caveat": "text"}


def reference(y, s, scale, grid):
    """Written from the joint density: integrate mu numerically (Gauss-Hermite around its conditional mode) rather than
    using the closed-form marginal, for every grid point."""
    y, s, grid = np.asarray(y, float), np.asarray(s, float), np.asarray(grid, float)
    nodes, weights = np.polynomial.hermite_e.hermegauss(60)
    logpost, parts = [], []
    for tau in grid:
        v = s**2 + tau**2
        V = 1 / np.sum(1 / v)
        m = V * np.sum(y / v)
        mus = m + math.sqrt(V) * nodes
        like = np.exp(np.sum(stats.norm.logpdf(y[None, :], mus[:, None], np.sqrt(v)[None, :]), axis=1)
                      - np.sum(stats.norm.logpdf(y, m, np.sqrt(v))))
        # the integral over mu of the records' density, up to a constant: sqrt(V) * sum of weights * f(mu) / phi(node)
        log_marg = np.log(weights @ (like / stats.norm.pdf(nodes))) + np.sum(stats.norm.logpdf(y, m, np.sqrt(v))) \
            + 0.5 * math.log(V)
        logpost.append(-tau**2 / (2 * scale**2) + log_marg)
        B = s**2 / v
        parts.append((m, V, B * m + (1 - B) * y, s**2 * tau**2 / v + B**2 * V))
    logpost = np.array(logpost)
    p = np.exp(logpost - logpost.max())
    p /= p.sum()
    means = sum(pi * part[2] for pi, part in zip(p, parts))
    pos = sum(pi * stats.norm.sf(0, part[2], np.sqrt(part[3])) for pi, part in zip(p, parts))
    return {"probs": p, "tau_mean": float(p @ grid), "mu_mean": float(sum(pi * part[0] for pi, part in zip(p, parts))),
            "means": means, "prob_positive": pos, "parts": parts}


def exact_ppc(y, s, scale, grid):
    ref = reference(y, s, scale, grid)
    nodes, weights = np.polynomial.hermite_e.hermegauss(80)
    total = 0.0
    for p, tau, (m, V, _, _) in zip(ref["probs"], grid, ref["parts"]):
        mus = m + math.sqrt(V) * nodes
        inner = 1 - np.prod(stats.norm.cdf((y.max() - mus[:, None]) / np.sqrt(s**2 + tau**2)), axis=1)
        total += p * float(weights @ inner) / math.sqrt(2 * math.pi)
    return total


def simulated_group(seed, n=12, tau=0.01):
    rng = np.random.default_rng(seed)
    se = rng.uniform(0.006, 0.04, n)
    return 0.003 + tau * rng.standard_normal(n) + se * rng.standard_normal(n), se


def check_tau(s, y, se, scale, grid, label):
    got = np.asarray(s.call("tau_posterior", y, se, scale, grid), dtype=float).ravel()
    expect.true(got.shape == (len(grid),), f"`tau_posterior({label})` should hold one probability per grid point ({len(grid)}), but has shape {got.shape}.")
    expect.close(got.sum(), 1.0, tol=1e-9, what=f"tau_posterior({label}).sum()")
    want = reference(y, se, scale, grid)["probs"]
    expect.true(np.allclose(got, want, rtol=1e-6, atol=1e-12),
                f"`tau_posterior({label})` puts its largest mass at tau = {grid[int(np.argmax(got))]:.4f} with probability "
                f"{got.max():.4f}; the posterior's mode is at {grid[int(np.argmax(want))]:.4f} with {want.max():.4f}.")


def check_managers(s, y, se, scale, grid, label):
    got = s.call("manager_posteriors", y, se, scale, grid)
    expect.true(isinstance(got, dict) and {"tau_mean", "mu_mean", "means", "prob_positive"} <= set(got),
                f"`manager_posteriors({label})` should return a dict with tau_mean, mu_mean, means and prob_positive, but returned {short(got)}.")
    ref = reference(y, se, scale, grid)
    expect.close(got["tau_mean"], ref["tau_mean"], rel=1e-6, what=f'manager_posteriors({label})["tau_mean"]')
    expect.close(got["mu_mean"], ref["mu_mean"], rel=1e-6, tol=1e-12, what=f'manager_posteriors({label})["mu_mean"]')
    for key in ("means", "prob_positive"):
        values = np.asarray(got[key], dtype=float).ravel()
        expect.true(values.shape == (len(y),) and np.allclose(values, ref[key], rtol=1e-6, atol=1e-10),
                    f'`manager_posteriors({label})["{key}"]` does not match the posterior averaged over the tau grid.')
    return got


@check("tau_posterior: the twenty, under the central prior", concept="stat.hierarchical_models",
       feedback="At each grid value of tau, multiply the half-normal prior density by the records' density with mu "
       "integrated out: V^(1/2) times the product over managers of (se^2 + tau^2)^(-1/2) exp(-(estimate - mu_tau)^2 / "
       "(2 (se^2 + tau^2))), with mu_tau the precision-weighted mean and V its variance. Normalise over the grid; work in "
       "logs to avoid underflow.")
def tau_central(s):
    check_tau(s, Y, S, 0.02, GRID, "alphas, ses, 0.02, grid")


@check("manager_posteriors: averaging over tau", concept="stat.prior_sensitivity",
       feedback="Given tau, a manager's alpha is normal with mean B mu_tau + (1 - B) estimate and variance "
       "se^2 tau^2 / (se^2 + tau^2) + B^2 V, where B = se^2 / (se^2 + tau^2): the last term carries mu's uncertainty. "
       "Average the means, and the probabilities of a positive alpha, over the tau posterior.")
def managers_central(s):
    check_managers(s, Y, S, 0.02, GRID, "alphas, ses, 0.02, grid")


@check("The sceptic's and the enthusiast's priors", concept="stat.prior_sensitivity",
       feedback="Use the prior scale you are given: a half-normal with scale 0.005 says managers barely differ, one with "
       "scale 0.05 allows wide differences. The same machinery gives each answer.")
def other_priors(s):
    check_managers(s, Y, S, 0.005, GRID, "alphas, ses, 0.005, grid")
    check_managers(s, Y, S, 0.05, GRID, "alphas, ses, 0.05, grid")


@check("best_record_check: the replicated best record", category="numerical", concept="stat.posterior_predictive",
       feedback="Each replicate draws tau from its grid posterior, mu from N(mu_tau, V), twenty true alphas from "
       "N(mu, tau^2) and twenty records from N(alpha_j, se_j^2), then takes the largest. Skipping any layer, for instance "
       "plugging in the best tau and mu, gives a check that is too sure of the model.")
def ppc(s):
    n = 40_000
    got = s.call("best_record_check", Y, S, 0.02, GRID, n, np.random.default_rng(20261257))
    p = exact_ppc(Y, S, 0.02, GRID)
    expect.estimate(got, p, math.sqrt(p * (1 - p) / n), what="best_record_check(alphas, ses, 0.02, grid, 40_000, rng)")


@check("Every draw comes from rng", category="quality", concept="se.reproducibility",
       feedback="Draw tau, mu, the alphas and the records from the `rng` you are given.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="best_record_check"), "`best_record_check` draws from global random state.")
    # The p-value is a count over n_rep, so two seeds can tie by chance (about one in 75 at n_rep = 2,000): one seed must
    # reproduce itself, and at least one of three other seeds must differ.
    call = lambda seed: float(s.call("best_record_check", Y, S, 0.02, GRID, 2000, np.random.default_rng(seed)))
    first = call(20260214)
    expect.true(call(20260214) == first, "`best_record_check(..., rng)` gave different results for the same seed. Every "
                "random draw should come from the `rng` argument, so that a seed reproduces a result exactly.")
    expect.true(any(call(seed) != first for seed in (7, 8, 9)), "`best_record_check(..., rng)` gave the same result for "
                "four different seeds. The function does not seem to draw anything from the `rng` it was given.")


@check("FINDINGS: how much is the prior", concept="stat.prior_sensitivity",
       feedback="Each figure comes from manager_posteriors on the grid 0 to 0.08 in steps of 0.0005 with half-normal "
       "scales 0.005 (sceptic), 0.02 (central) and 0.05 (wide); the leader is the manager with the highest posterior "
       "mean; the check uses best_record_check with the central prior, 20,000 replicates and seed 20261256.")
def findings(s):
    found = s.findings(FIELDS)
    leaders = set()
    for label, scale in SCALES.items():
        ref = reference(Y, S, scale, GRID)
        leaders.add(NAMES[int(np.argmax(ref["means"]))])
        expect.close(found[f"tau_mean_{label}"], ref["tau_mean"], rel=1e-6, what=f'FINDINGS["tau_mean_{label}"]')
        expect.close(found[f"shearwater_{label}"], ref["means"][SW], rel=1e-6, what=f'FINDINGS["shearwater_{label}"]')
        expect.close(found[f"greenshank_{label}"], ref["means"][GS], rel=1e-6, what=f'FINDINGS["greenshank_{label}"]')
    expect.true(bool(found["leader_robust"]) == (len(leaders) == 1),
                f'FINDINGS["leader_robust"]: the manager with the highest posterior mean under each prior is {sorted(leaders)}.')
    p = exact_ppc(Y, S, 0.02, GRID)
    expect.estimate(found["ppc_best_record"], p, math.sqrt(p * (1 - p) / 20_000), what='FINDINGS["ppc_best_record"]')
    expect.true(bool(found["model_fits_best_record"]) == (0.05 <= float(found["ppc_best_record"]) <= 0.95),
                'FINDINGS["model_fits_best_record"] should follow from the p-value: between 0.05 and 0.95.')


@check("Hidden check", hidden=True, category="correctness", concept="stat.hierarchical_models",
       feedback="A hidden case uses another group of managers and a coarser grid. Nothing should assume twenty managers or "
       "the brief's grid.")
def other_group(s):
    y, se = simulated_group(20261258)
    grid = np.arange(0, 0.06 + 1e-12, 0.002)
    check_tau(s, y, se, 0.01, grid, "another group, a coarser grid")
    check_managers(s, y, se, 0.01, grid, "another group, a coarser grid")


@check("Hidden check", hidden=True, category="edge", concept="stat.prior_sensitivity",
       feedback="A hidden case uses a prior so tight that most of its mass sits at tau = 0, complete pooling. At "
       "tau = 0 every alpha equals mu, so a manager's alpha is uncertain only through mu; nothing may divide by tau.")
def tight_prior(s):
    check_managers(s, Y, S, 0.0003, GRID, "alphas, ses, 0.0003, grid")
