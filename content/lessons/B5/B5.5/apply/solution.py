# The contractor's sampler, repaired. The three defects were:
#   1. Rejected proposals were dropped: a Metropolis chain must record its current state at every step.
#   2. The sampler moves on log tau but used the density of tau: the density of log tau carries the Jacobian, tau,
#      so the log target needs + log tau. Without it the chain under-weights large tau.
#   3. Proposals came from np.random rather than rng, so a seed did not reproduce a run.
import numpy as np
import pandas as pd


def log_posterior(mu, tau, estimates, ses, prior_scale):
    """Log posterior density of (mu, tau), up to a constant."""
    variances = ses**2 + tau**2
    loglik = -0.5 * np.sum(np.log(variances) + (estimates - mu) ** 2 / variances)
    return loglik - tau**2 / (2 * prior_scale**2)


def log_target(mu, log_tau, estimates, ses, prior_scale):
    """Log density of (mu, log tau): the posterior of (mu, tau) times the Jacobian d tau / d log tau = tau."""
    return log_posterior(mu, np.exp(log_tau), estimates, ses, prior_scale) + log_tau


def sample(estimates, ses, prior_scale, start, steps, n_steps, rng):
    """Random-walk Metropolis on (mu, log tau). Returns an array of (mu, tau) draws, one per step, and the
    acceptance rate."""
    estimates, ses = np.asarray(estimates, dtype=float), np.asarray(ses, dtype=float)
    mu, log_tau = start
    current = log_target(mu, log_tau, estimates, ses, prior_scale)
    draws, accepted = np.empty((n_steps, 2)), 0
    for i in range(n_steps):
        proposal = np.array([mu, log_tau]) + np.asarray(steps) * rng.standard_normal(2)
        candidate = log_target(proposal[0], proposal[1], estimates, ses, prior_scale)
        if np.log(rng.random()) < candidate - current:
            mu, log_tau = proposal
            current = candidate
            accepted += 1
        draws[i] = mu, np.exp(log_tau)
    return draws, accepted / n_steps


def effective_sample_size(draws):
    x = np.asarray(draws, dtype=float)
    centred = x - x.mean()
    total = 0.0
    for lag in range(1, len(x)):
        rho = (centred[:-lag] @ centred[lag:]) / (centred @ centred)
        if rho <= 0:
            break
        total += rho
    return len(x) / (1 + 2 * total)


def r_hat(chains):
    chains = np.asarray(chains, dtype=float)
    n = chains.shape[1]
    within = chains.var(axis=1, ddof=1).mean()
    between = n * chains.mean(axis=1).var(ddof=1)
    return float(np.sqrt(((n - 1) / n * within + between / n) / within))


def run_chains(estimates, ses, prior_scale, n_chains, n_steps, burn_in, rng):
    """Chains from starts scattered around the records' mean and over a wide range of tau, each with its burn-in
    discarded: an array of shape (n_chains, n_steps - burn_in, 2) of (mu, tau)."""
    estimates, ses = np.asarray(estimates, dtype=float), np.asarray(ses, dtype=float)
    centre, spread = estimates.mean(), estimates.std()
    steps = (0.5 * ses.min() + 0.25 * spread, 0.4)
    out = []
    for k in range(n_chains):
        start = (centre + spread * (2 * k / max(n_chains - 1, 1) - 1), np.log(spread) + 2 * (k % 2) - 1)
        draws, _ = sample(estimates, ses, prior_scale, start, steps, n_steps, rng)
        out.append(draws[burn_in:])
    return np.array(out)


table = pd.read_csv("review_table.csv")
chains = run_chains(table["alpha"], table["alpha_se"], 0.02, 4, 20_000, 2_000, np.random.default_rng(20261276))
results = {}
for i, name in enumerate(("mu", "tau")):
    values = chains[:, :, i]
    ess = sum(effective_sample_size(c) for c in values)
    results[name] = (float(values.mean()), float(values.std(ddof=1) / np.sqrt(ess)), r_hat(values), ess)

FINDINGS = {
    "mu_mean": results["mu"][0], "tau_mean": results["tau"][0],
    "mu_mcse": results["mu"][1], "tau_mcse": results["tau"][1],
    "r_hat_mu": results["mu"][2], "r_hat_tau": results["tau"][2],
    "ess_mu": results["mu"][3], "ess_tau": results["tau"][3],
    "converged": all(r[2] < 1.01 and r[3] >= 400 for r in results.values()),
    "defects": "Rejected proposals were dropped instead of repeating the current state; the target on log tau lacked "
               "the Jacobian term log tau; and proposals were drawn from np.random instead of rng.",
}
print(FINDINGS)
