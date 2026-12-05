# The contractor's sampler for the manager-skill hierarchy, as delivered. It has three defects.
#
# Model: each record's alpha estimate is N(a_j, se_j^2), the true alphas a_j are N(mu, tau^2), mu has a flat prior
# and tau a half-normal prior with scale prior_scale. The a_j are integrated out, so each estimate is
# N(mu, se_j^2 + tau^2), and the sampler works on (mu, log tau) with random-walk Metropolis proposals.
import numpy as np
import pandas as pd


def log_posterior(mu, tau, estimates, ses, prior_scale):
    """Log posterior density of (mu, tau), up to a constant."""
    variances = ses**2 + tau**2
    loglik = -0.5 * np.sum(np.log(variances) + (estimates - mu) ** 2 / variances)
    return loglik - tau**2 / (2 * prior_scale**2)


def sample(estimates, ses, prior_scale, start, steps, n_steps, rng):
    """Random-walk Metropolis on (mu, log tau). Returns an array of (mu, tau) draws and the acceptance rate."""
    estimates, ses = np.asarray(estimates, dtype=float), np.asarray(ses, dtype=float)
    mu, log_tau = start
    current = log_posterior(mu, np.exp(log_tau), estimates, ses, prior_scale)
    draws, accepted = [], 0
    for _ in range(n_steps):
        proposal = np.array([mu, log_tau]) + np.asarray(steps) * np.random.standard_normal(2)
        candidate = log_posterior(proposal[0], np.exp(proposal[1]), estimates, ses, prior_scale)
        if np.log(rng.random()) < candidate - current:
            mu, log_tau = proposal
            current = candidate
            accepted += 1
            draws.append((mu, np.exp(log_tau)))
    return np.array(draws), accepted / n_steps


table = pd.read_csv("review_table.csv")
draws, rate = sample(table["alpha"], table["alpha_se"], 0.02, (0.0, np.log(0.01)), (0.004, 0.5), 20_000,
                     np.random.default_rng(20261263))
print(f"{len(draws)} draws, acceptance {rate:.3f}, mean mu {draws[:, 0].mean():.5f}, mean tau {draws[:, 1].mean():.5f}")
