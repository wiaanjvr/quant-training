import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

TABLE = pd.read_csv("review_table.csv")
Y, S = TABLE["alpha"].to_numpy(), TABLE["alpha_se"].to_numpy()
NAMES = list(TABLE["manager"])
GS, SW = NAMES.index("Greenshank Equity Income"), NAMES.index("Shearwater Global Growth")
FIELDS = {"pi_mean": "number", "mu_s_mean": "number", "r_hat_pi": "number", "r_hat_mu_s": "number", "ess_pi": "number",
          "ess_mu_s": "number", "expected_skilled": "number", "greenshank_skilled": "number",
          "shearwater_skilled": "number", "expected_skilled_flat": "number", "reweight_ess": "number", "converged": "bool"}


def log_post_ref(pi, mu, y, s):
    """scipy's densities, an independent route to the brief's posterior (constants included)."""
    if not 0 < pi < 1:
        return -math.inf
    mix = pi * stats.norm.pdf(y, mu, np.sqrt(s**2 + 0.02**2)) + (1 - pi) * stats.norm.pdf(y, 0, np.sqrt(s**2 + 0.005**2))
    return float(np.sum(np.log(mix)) + stats.beta.logpdf(pi, 1, 4) + stats.norm.logpdf(mu, 0.03, 0.02))


def cond_ref(draws, y, s):
    draws = np.asarray(draws, float).reshape(-1, 2)
    p, m = draws[:, :1], draws[:, 1:]
    a = p * stats.norm.pdf(y, m, np.sqrt(s**2 + 0.02**2))
    b = (1 - p) * stats.norm.pdf(y, 0, np.sqrt(s**2 + 0.005**2))
    return a / (a + b)


def grid_reference(y, s, flat=False):
    """Posterior expectations on a midpoint grid over (pi_s, mu_s)."""
    pis = (np.arange(800) + 0.5) / 800
    mus = np.linspace(-0.07, 0.17, 801)
    f0 = stats.norm.pdf(y, 0, np.sqrt(s**2 + 0.005**2))
    sd1 = np.sqrt(s**2 + 0.02**2)
    loglike = np.zeros((800, 801))
    for j in range(len(y)):
        loglike += np.log(pis[:, None] * stats.norm.pdf(y[j], mus, sd1[j])[None, :] + (1 - pis[:, None]) * f0[j])
    logp = loglike + stats.norm.logpdf(mus, 0.03, 0.02)[None, :] + (0 if flat else stats.beta.logpdf(pis, 1, 4)[:, None])
    w = np.exp(logp - logp.max())
    w /= w.sum()
    probs = np.empty(len(y))
    for j in range(len(y)):
        f1 = pis[:, None] * stats.norm.pdf(y[j], mus, sd1[j])[None, :]
        probs[j] = np.sum(w * f1 / (f1 + (1 - pis[:, None]) * f0[j]))
    return {"pi": float(w.sum(axis=1) @ pis), "mu_s": float(w.sum(axis=0) @ mus), "probs": probs}


REF = grid_reference(Y, S)


def ess_ref(x):
    x = np.asarray(x, dtype=float)
    n = len(x)
    d = x - x.mean()
    if not np.any(d):
        return float(n)
    f = np.fft.rfft(d, 2 * n)
    acov = np.fft.irfft(f * np.conj(f))[:n] / n
    rho = acov[1:] / acov[0]
    stop = np.flatnonzero(rho <= 0)
    return n / (1 + 2 * (rho[: stop[0]] if len(stop) else rho).sum())


def rhat_ref(chains):
    m, n = chains.shape
    W = chains.var(axis=1, ddof=1).mean()
    B = n * chains.mean(axis=1).var(ddof=1)
    return math.sqrt(((n - 1) / n * W + B / n) / W)


def mc_estimate(series_by_chain, truth, label):
    """A posterior mean from several chains, judged by its Monte Carlo error from the chains' own ESS."""
    series_by_chain = np.atleast_2d(series_by_chain)
    ess = sum(ess_ref(c) for c in series_by_chain)
    se = float(series_by_chain.std(ddof=1) / math.sqrt(ess))
    expect.estimate(float(series_by_chain.mean()), truth, se, what=label)


def simulated_group(seed, n=12):
    rng = np.random.default_rng(seed)
    se = rng.uniform(0.006, 0.03, n)
    skilled = np.arange(n) < 2
    alpha = np.where(skilled, 0.035 + 0.01 * rng.standard_normal(n), 0.004 * rng.standard_normal(n))
    return alpha + se * rng.standard_normal(n), se


def unskilled_group(seed, n=12):
    rng = np.random.default_rng(seed)
    se = rng.uniform(0.006, 0.03, n)
    return 0.004 * rng.standard_normal(n) + se * rng.standard_normal(n), se


def chains_of(s, y, se, n_chains, n_steps, burn_in, seed, label):
    got = np.asarray(s.call("sample_skill", y, se, n_chains, n_steps, burn_in, np.random.default_rng(seed)), dtype=float)
    shape = (n_chains, n_steps - burn_in, 2)
    expect.true(got.shape == shape, f"`sample_skill({label})` should have shape {shape}, but has {got.shape}.")
    expect.true(np.all((got[:, :, 0] > 0) & (got[:, :, 0] < 1)), f"`sample_skill({label})` holds a share pi_s outside (0, 1).")
    return got


@check("log_posterior: the mixture model", concept="stat.metropolis_hastings",
       feedback="Each record's density is (1 - pi_s) N(0, se^2 + 0.005^2) + pi_s N(mu_s, se^2 + 0.02^2); sum the logs over "
       "the records and add the log priors, Beta(1, 4) for pi_s and N(0.03, 0.02^2) for mu_s. Outside 0 < pi_s < 1 the "
       "log posterior is minus infinity. Only differences matter, so constants may be dropped.")
def log_post(s):
    points = [(0.2, 0.03), (0.05, 0.01), (0.6, 0.08), (0.17, -0.02)]
    got = [float(s.call("log_posterior", p, m, Y, S)) for p, m in points]
    want = [log_post_ref(p, m, Y, S) for p, m in points]
    for (p, m), g, w in zip(points[1:], got[1:], want[1:]):
        expect.close(g - got[0], w - want[0], rel=1e-9, tol=1e-9,
                     what=f"log_posterior({p}, {m}, ...) - log_posterior(0.2, 0.03, ...)")
    for p in (0.0, 1.0, -0.1):
        value = float(s.call("log_posterior", p, 0.03, Y, S))
        expect.true(value == -math.inf, f"`log_posterior({p}, 0.03, ...)` should be minus infinity, but is {value}.")


@check("sample_skill: chains that agree with each other and with a grid", concept="stat.mcmc_diagnostics",
       feedback="Sample (logit pi_s, mu_s) so the share cannot leave (0, 1), and include the Jacobian pi_s (1 - pi_s) in "
       "the target; without it the chains overweight shares near 0 and 1. Start the chains apart and discard the burn-in; "
       "R-hat must be below 1.01 and the means must match a grid evaluation within Monte Carlo error.")
def chains_agree(s):
    got = chains_of(s, Y, S, 4, 12_000, 2_000, 20261285, "the table, 4, 12_000, 2_000, rng")
    for i, name in enumerate(("pi_s", "mu_s")):
        r = rhat_ref(got[:, :, i])
        expect.true(r < 1.01, f"R-hat for {name} across the four chains is {r:.4f}; the firm's standard is below 1.01.")
    mc_estimate(got[:, :, 0], REF["pi"], "the posterior mean of pi_s")
    mc_estimate(got[:, :, 1], REF["mu_s"], "the posterior mean of mu_s")


@check("prob_skilled: averaging each manager's conditional probability", concept="stat.posterior_predictive",
       feedback="For each draw, a manager's probability of being skilled is pi_s f1 / (pi_s f1 + (1 - pi_s) f0), with f1 "
       "and f0 the record's density under the skilled and unskilled parts. Average it over the draws; return one "
       "probability per manager, in order.")
def probs_exact(s):
    draws = np.array([[0.1, 0.03], [0.3, 0.05], [0.2, 0.0]])
    got = np.asarray(s.call("prob_skilled", draws, Y, S), dtype=float).ravel()
    want = cond_ref(draws, Y, S).mean(axis=0)
    expect.true(got.shape == (len(Y),) and np.allclose(got, want, rtol=1e-9, atol=1e-12),
                f"`prob_skilled(three draws, ...)` gave {np.round(got[:4], 4)}... but should give {np.round(want[:4], 4)}...")


@check("prior_weights: moving the draws to another prior", concept="stat.importance_sampling",
       feedback="Draws made under the Beta(1, 4) prior on pi_s become draws under a Beta(c, d) prior when weighted by the "
       "ratio of the two prior densities (the likelihood is the same). Normalise the weights to sum to one; their "
       "effective number is one over the sum of their squares.")
def weights(s):
    pis = np.array([0.05, 0.1, 0.2, 0.4, 0.7])
    got = s.call("prior_weights", pis, 1, 1)
    expect.true(isinstance(got, (tuple, list)) and len(got) == 2, f"`prior_weights(...)` should return (weights, effective_number), but returned {short(got)}.")
    w = stats.beta.pdf(pis, 1, 1) / stats.beta.pdf(pis, 1, 4)
    w /= w.sum()
    expect.true(np.allclose(np.asarray(got[0], float).ravel(), w, rtol=1e-9), f"`prior_weights(...)[0]` should be {np.round(w, 4)}.")
    expect.close(got[1], 1 / np.sum(w**2), rel=1e-9, what="prior_weights(...)[1]")


@check("Every draw comes from rng", category="quality", concept="se.reproducibility",
       feedback="Draw every proposal and every uniform from the `rng` you are given.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="sample_skill"), "`sample_skill` draws from global random state.")
    s.expect_reproducible("sample_skill", Y, S, 2, 300, 100)


@check("FINDINGS: skilled or not, and how much the prior matters", concept="stat.prior_sensitivity",
       feedback="Recompute from sample_skill(alpha, alpha_se, 4, 20_000, 2_000, np.random.default_rng(20261284)): means "
       "over all retained draws; R-hat and effective sample sizes (summed over chains) as in the Implement; the expected "
       "number skilled is the sum of prob_skilled; the flat-prior figure reweights every draw with prior_weights(pi, 1, 1).")
def findings(s):
    found = s.findings(FIELDS)
    got = chains_of(s, Y, S, 4, 20_000, 2_000, 20261284, "the findings' chains")
    pooled = got.reshape(-1, 2)
    cond = cond_ref(pooled, Y, S)
    for i, name in enumerate(("pi", "mu_s")):
        values = got[:, :, i]
        expect.close(found[f"{name}_mean"], values.mean(), rel=1e-9, tol=1e-12, what=f'FINDINGS["{name}_mean"]')
        expect.close(found[f"r_hat_{name}"], rhat_ref(values), rel=1e-6, what=f'FINDINGS["r_hat_{name}"]')
        expect.close(found[f"ess_{name}"], sum(ess_ref(c) for c in values), rel=1e-6, what=f'FINDINGS["ess_{name}"]')
    expect.close(found["expected_skilled"], cond.sum(axis=1).mean(), rel=1e-9, what='FINDINGS["expected_skilled"]')
    expect.close(found["greenshank_skilled"], cond[:, GS].mean(), rel=1e-9, what='FINDINGS["greenshank_skilled"]')
    expect.close(found["shearwater_skilled"], cond[:, SW].mean(), rel=1e-9, what='FINDINGS["shearwater_skilled"]')
    n = got.shape[1]
    totals = cond.sum(axis=1).reshape(4, n)
    mc_estimate(totals, REF["probs"].sum(), "the expected number of skilled managers")
    mc_estimate(cond[:, SW].reshape(4, n), REF["probs"][SW], "Shearwater's probability of skill")
    w = stats.beta.pdf(pooled[:, 0], 1, 1) / stats.beta.pdf(pooled[:, 0], 1, 4)
    w /= w.sum()
    flat = float(w @ cond.sum(axis=1))
    expect.close(found["expected_skilled_flat"], flat, rel=1e-6, what='FINDINGS["expected_skilled_flat"]')
    expect.close(found["reweight_ess"], 1 / np.sum(w**2), rel=1e-6, what='FINDINGS["reweight_ess"]')
    ok = all(rhat_ref(got[:, :, i]) < 1.01 and sum(ess_ref(c) for c in got[:, :, i]) >= 400 for i in range(2))
    expect.true(bool(found["converged"]) == ok, 'FINDINGS["converged"] should say whether both R-hats are below 1.01 and both effective sample sizes at least 400.')


@check("report.md for Ingrid", category="quality", concept="stat.mcmc_diagnostics",
       feedback="Write `report.md` from your code with sections headed Model, Diagnostics, Results and Limitations, each at "
       "least 30 words, stating both R-hats, the expected number of skilled managers under each prior, and Greenshank's "
       "and Shearwater's probabilities of skill, each written from the computed value.")
def report(s):
    found = s.findings(FIELDS)
    s.report(["Model", "Diagnostics", "Results", "Limitations"], min_words=30)
    s.expect_figures_reported({"R-hat for pi_s": found["r_hat_pi"], "R-hat for mu_s": found["r_hat_mu_s"],
                               "the expected number skilled": found["expected_skilled"],
                               "the expected number skilled under a flat prior": found["expected_skilled_flat"],
                               "Greenshank's probability": found["greenshank_skilled"],
                               "Shearwater's probability": found["shearwater_skilled"]}, rel=0.005)


@check("Hidden check", hidden=True, category="correctness", concept="stat.metropolis_hastings",
       feedback="A hidden case samples a smaller group with two genuinely skilled managers. Nothing in the sampler should "
       "depend on twenty managers or on the buy list's numbers; the chains must agree with each other and with a grid.")
def other_group(s):
    y, se = simulated_group(20261286)
    ref = grid_reference(y, se)
    got = chains_of(s, y, se, 4, 10_000, 2_000, 20261287, "a hidden group")
    for i in range(2):
        expect.true(rhat_ref(got[:, :, i]) < 1.01, "On a hidden group the chains disagree (R-hat at least 1.01).")
    mc_estimate(got[:, :, 0], ref["pi"], "the posterior mean of pi_s on a hidden group")
    cond = cond_ref(got.reshape(-1, 2), y, se)
    mc_estimate(cond.sum(axis=1).reshape(4, -1), ref["probs"].sum(), "the expected number skilled on a hidden group")


@check("Hidden check", hidden=True, category="edge", concept="stat.mcmc_diagnostics",
       feedback="A hidden case has no skilled managers at all, so the posterior of the skilled share is pulled towards zero. "
       "A sampler on logit(pi_s) must include the Jacobian pi_s (1 - pi_s), which is what lets it represent shares close "
       "to zero correctly; its chains must still agree and match a grid evaluation.")
def nobody_skilled(s):
    y, se = unskilled_group(20261288)
    ref = grid_reference(y, se)
    got = chains_of(s, y, se, 4, 12_000, 2_000, 20261289, "a hidden group")
    for i in range(2):
        expect.true(rhat_ref(got[:, :, i]) < 1.01, "On a hidden group the chains disagree (R-hat at least 1.01).")
    mc_estimate(got[:, :, 0], ref["pi"], "the posterior mean of pi_s on a hidden group")
    cond = cond_ref(got.reshape(-1, 2), y, se)
    mc_estimate(cond.sum(axis=1).reshape(4, -1), ref["probs"].sum(), "the expected number skilled on a hidden group")
