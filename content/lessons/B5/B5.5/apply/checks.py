import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

TABLE = pd.read_csv("review_table.csv")
Y, S = TABLE["alpha"].to_numpy(), TABLE["alpha_se"].to_numpy()
FIELDS = {"mu_mean": "number", "tau_mean": "number", "mu_mcse": "number", "tau_mcse": "number", "r_hat_mu": "number",
          "r_hat_tau": "number", "ess_mu": "number", "ess_tau": "number", "converged": "bool", "defects": "text"}


def grid_reference(y, s, scale):
    """Posterior means of mu and tau on a fine grid of tau, with mu integrated out in closed form (B5.4)."""
    grid = np.arange(0, 6 * scale + 0.1 + 1e-12, 0.0001)
    logw, ms = [], []
    for tau in grid:
        v = s**2 + tau**2
        V = 1 / np.sum(1 / v)
        m = V * np.sum(y / v)
        logw.append(-tau**2 / (2 * scale**2) + 0.5 * math.log(V) - 0.5 * np.sum(np.log(v)) - 0.5 * np.sum((y - m) ** 2 / v))
        ms.append(m)
    w = np.exp(np.array(logw) - max(logw))
    w /= w.sum()
    return float(w @ np.array(ms)), float(w @ grid)


def ess_ref(x):
    x = np.asarray(x, dtype=float)
    n = len(x)
    d = x - x.mean()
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


MU, TAU = grid_reference(Y, S, 0.02)


def simulated_group(seed, n=15):
    rng = np.random.default_rng(seed)
    se = rng.uniform(0.006, 0.035, n)
    return 0.002 + 0.008 * rng.standard_normal(n) + se * rng.standard_normal(n), se


def sampled(s, y, se, scale, start, steps, n, seed, label):
    got = s.call("sample", y, se, scale, start, steps, n, np.random.default_rng(seed))
    expect.true(isinstance(got, (tuple, list)) and len(got) == 2, f"`sample({label})` should return (draws, acceptance_rate), but returned {short(got)}.")
    draws = np.asarray(got[0], dtype=float)
    expect.true(draws.shape == (n, 2), f"`sample({label})` with {n} steps returned draws of shape {draws.shape}: a Metropolis chain "
                f"has one state per step, (n_steps, 2), whether the proposal was accepted or not.")
    return draws, float(got[1])


def agree(values_mu, values_tau, mu, tau, label):
    """Posterior means judged by their Monte Carlo error from the chains' own ESS. The ESS stops at the first
    non-positive autocorrelation and slightly overstates the information in a slowly mixing tau, and the means' tails
    are a little heavier than normal: over 4,000 replicas each of the fixed-sampler checks, a correct sampler went
    beyond 4 standard errors about once in 2,000, hence z = 4.5. A missing Jacobian still lands 6 or more away."""
    for values, truth, name in ((values_mu, mu, "mu"), (values_tau, tau, "tau")):
        ess = sum(ess_ref(c) for c in np.atleast_2d(values))
        se = float(np.std(values, ddof=1) / math.sqrt(ess))
        expect.estimate(float(np.mean(values)), truth, se, z=4.5, what=f"the posterior mean of {name} from {label}")


@check("sample: one state per step", concept="stat.metropolis_hastings",
       feedback="A rejected proposal is not discarded: the chain stays where it is and that state is recorded again. "
       "Every step adds exactly one row, and the number of repeated rows equals the number of rejections.")
def one_per_step(s):
    draws, rate = sampled(s, Y, S, 0.02, (0.0, math.log(0.01)), (0.004, 0.5), 5000, 20261277, "table, 0.02, start, steps, 5000, rng")
    repeats = int(np.sum(np.all(draws[1:] == draws[:-1], axis=1)))
    expect.true(abs(repeats - (1 - rate) * 5000) <= 1.5,
                f"With an acceptance rate of {rate:.3f} about {(1 - rate) * 5000:.0f} rows should repeat, but {repeats} do.")
    expect.true(np.all(draws[:, 1] > 0), "Every tau in the draws should be positive.")


@check("sample: a seed reproduces the run", category="quality", concept="se.reproducibility",
       feedback="Every random number, proposals included, must come from the `rng` passed in. One of the three defects "
       "breaks this.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="sample"), "`sample` still draws from global random state.")
    s.expect_reproducible("sample", Y, S, 0.02, (0.0, math.log(0.01)), (0.004, 0.5), 300)


@check("sample: the posterior the grid knows", concept="stat.metropolis_hastings",
       feedback="On the twenty managers the grid of B5.4 puts the posterior means at about 0.0065 for mu and 0.0129 for "
       "tau. The sampler moves on log tau, so its target must be the density of log tau: the density of tau times the "
       "Jacobian, tau. Without that term it favours small values of tau.")
def matches_grid(s):
    draws, _ = sampled(s, Y, S, 0.02, (0.006, math.log(0.012)), (0.006, 0.4), 40_000, 20261278, "a long chain")
    agree(draws[4000:, 0], draws[4000:, 1], MU, TAU, "one long chain")


@check("sample: from a start near tau = 0", category="edge", concept="stat.metropolis_hastings",
       feedback="Started with tau almost zero, a correct sampler climbs out within its burn-in and settles on the same "
       "posterior. The Jacobian term matters most here: without it the density of log tau stays flat as tau shrinks.")
def small_start(s):
    draws, _ = sampled(s, Y, S, 0.02, (0.0, -8.0), (0.006, 0.4), 30_000, 20261282, "a start with tau near zero")
    agree(draws[5000:, 0], draws[5000:, 1], MU, TAU, "a chain started near tau = 0")


@check("run_chains: four chains that agree with each other and with the grid", concept="stat.mcmc_diagnostics",
       feedback="Start the chains far apart (mu over at least the estimates' standard deviation, tau over a factor of "
       "four), discard the burn-in, and return (n_chains, n_steps - burn_in, 2) draws of (mu, tau). R-hat "
       "for each must be below 1.01, and the pooled means must match the grid within Monte Carlo error.")
def chains_agree(s):
    got = np.asarray(s.call("run_chains", Y, S, 0.02, 4, 20_000, 2_000, np.random.default_rng(20261279)), dtype=float)
    expect.true(got.shape == (4, 18_000, 2), f"`run_chains(table, 0.02, 4, 20_000, 2_000, rng)` should have shape (4, 18000, 2), but has {got.shape}.")
    for i, name in enumerate(("mu", "tau")):
        r = rhat_ref(got[:, :, i])
        expect.true(r < 1.01, f"R-hat for {name} across your four chains is {r:.4f}; the firm's standard is below 1.01.")
    agree(got[:, :, 0], got[:, :, 1], MU, TAU, "four chains")
    mu_spread, tau_ratio, shown = start_spread(s)
    expect.true(mu_spread >= 0.9 * Y.std() and tau_ratio >= 3,
                f"The four chains start at {shown}: too close together for R-hat to show anything. Spread the starting mu "
                "over at least the estimates' standard deviation and the starting tau over a factor of four.")


def start_spread(s):
    """The spread of the chains' starting points. When run_chains goes through `sample`, the starts are read from its
    calls ((mu, log tau), as the starter has it). Otherwise only the first retained state, after one Metropolis step,
    is visible: one step pulls the outermost chains inwards, so the spread is averaged over 20 seeds and judged against
    looser bars (two thirds of the required spread in mu, a factor of two in tau)."""
    starts, original = [], s.ns.get("sample")
    if callable(original):
        def spy(estimates, ses, prior_scale, start, *args, **kwargs):
            starts.append(np.ravel(np.asarray(start, dtype=float))[:2].copy())
            return original(estimates, ses, prior_scale, start, *args, **kwargs)
        s.ns["sample"] = spy
    try:
        first = np.asarray(s.call("run_chains", Y, S, 0.02, 4, 1, 0, np.random.default_rng(20261283)), dtype=float)[:, 0, :]
    finally:
        if callable(original):
            s.ns["sample"] = original
    if len(starts) >= 4:
        mu0, tau0 = np.array([p[0] for p in starts]), np.exp([p[1] for p in starts])
        return float(np.ptp(mu0)), float(tau0.max() / tau0.min()), np.round(np.column_stack([mu0, tau0]), 4).tolist()
    firsts = [first] + [np.asarray(s.call("run_chains", Y, S, 0.02, 4, 1, 0, np.random.default_rng(20261283 + k)),
                                   dtype=float)[:, 0, :] for k in range(1, 20)]
    mu_spread = float(np.mean([np.ptp(f[:, 0]) for f in firsts]))
    log_ratio = float(np.mean([np.log(f[:, 1].max() / f[:, 1].min()) for f in firsts]))
    return 1.5 * mu_spread, math.exp(1.5 * log_ratio), f"about {np.round(firsts[0], 4).tolist()} after one step"


@check("FINDINGS: the repaired sampler's report", concept="stat.mcmc_diagnostics",
       feedback="Recompute each figure from run_chains(..., 0.02, 4, 20_000, 2_000, np.random.default_rng(20261276)): "
       "means over all retained draws; R-hat as in the Implement; effective sample sizes summed over the four chains; "
       "Monte Carlo standard errors the standard deviation over the square root of that total.")
def findings(s):
    found = s.findings(FIELDS)
    got = np.asarray(s.call("run_chains", Y, S, 0.02, 4, 20_000, 2_000, np.random.default_rng(20261276)), dtype=float)
    for i, name in enumerate(("mu", "tau")):
        values = got[:, :, i]
        ess = sum(ess_ref(c) for c in values)
        expect.close(found[f"{name}_mean"], values.mean(), rel=1e-9, tol=1e-12, what=f'FINDINGS["{name}_mean"]')
        expect.close(found[f"r_hat_{name}"], rhat_ref(values), rel=1e-6, what=f'FINDINGS["r_hat_{name}"]')
        expect.close(found[f"ess_{name}"], ess, rel=1e-6, what=f'FINDINGS["ess_{name}"]')
        expect.close(found[f"{name}_mcse"], values.std(ddof=1) / math.sqrt(ess), rel=1e-6, what=f'FINDINGS["{name}_mcse"]')
    agree(got[:, :, 0], got[:, :, 1], MU, TAU, "the findings' chains")
    expect.true(bool(found["converged"]) == all(rhat_ref(got[:, :, i]) < 1.01 and sum(ess_ref(c) for c in got[:, :, i]) >= 400
                                                for i in range(2)),
                'FINDINGS["converged"] should say whether both R-hats are below 1.01 and both effective sample sizes at least 400.')


@check("Hidden check", hidden=True, category="correctness", concept="stat.hierarchical_models",
       feedback="A hidden case samples another group of managers under a tighter prior on tau. Starts and steps must come "
       "from the data you are given, not from the twenty managers' numbers.")
def other_group(s):
    y, se = simulated_group(20261280)
    mu, tau = grid_reference(y, se, 0.01)
    got = np.asarray(s.call("run_chains", y, se, 0.01, 4, 20_000, 2_000, np.random.default_rng(20261281)), dtype=float)
    expect.true(got.shape == (4, 18_000, 2), "run_chains on a hidden group returned the wrong shape.")
    for i in range(2):
        expect.true(rhat_ref(got[:, :, i]) < 1.01, "On a hidden group the chains disagree (R-hat at least 1.01).")
    agree(got[:, :, 0], got[:, :, 1], mu, tau, "a hidden group")
