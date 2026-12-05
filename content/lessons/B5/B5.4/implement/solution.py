import numpy as np
import pandas as pd
from scipy import special, stats


def normal_predictive(post_mean, post_sd, noise_sd):
    """Predictive for one new observation: the posterior's uncertainty plus the observation's own noise."""
    return float(post_mean), float(np.sqrt(post_sd**2 + noise_sd**2))


def predictive_interval(post_mean, post_sd, noise_sd, level):
    """Equal-tailed predictive interval at the given level."""
    mean, sd = normal_predictive(post_mean, post_sd, noise_sd)
    tail = (1 - level) / 2
    return float(stats.norm.ppf(tail, mean, sd)), float(stats.norm.ppf(1 - tail, mean, sd))


def betabinom_pmf(c, d, n):
    """P(k successes in n new trials) for k = 0..n under a Beta(c, d) posterior: C(n, k) B(c + k, d + n - k) / B(c, d)."""
    k = np.arange(n + 1)
    return np.exp(np.log(special.comb(n, k)) + special.betaln(c + k, d + n - k) - special.betaln(c, d))


def ppc_pvalue(observed, replicated):
    """Upper-tail posterior predictive p-value: the share of replicated statistics at least as large as observed."""
    return float(np.mean(np.asarray(replicated) >= observed))


def replicate_hits(post_mean, post_sd, monthly_sd, months, n_rep, rng):
    """Positive months in replicated records: an annual alpha from the posterior, then monthly active returns."""
    alphas = rng.normal(post_mean, post_sd, n_rep)
    active = rng.normal(alphas[:, None] / 12, monthly_sd, (n_rep, months))
    return (active > 0).sum(axis=1)


record = pd.read_csv("kittiwake_record.csv")
active = (record["fund_return"] - record["benchmark_return"]).to_numpy()
estimate = 12 * active.mean()
tracking_error = active.std(ddof=1) * np.sqrt(12)
se = tracking_error / np.sqrt(len(active) / 12)
precision = 1 / 0.02**2 + 1 / se**2
post_mean, post_sd = (estimate / se**2) / precision, precision**-0.5

mean, sd = normal_predictive(post_mean, post_sd, tracking_error)
hits = int((active > 0).sum())
pmf = betabinom_pmf(10 + hits, 10 + len(active) - hits, 12)
replicated = replicate_hits(post_mean, post_sd, tracking_error / np.sqrt(12), 12, 20_000, np.random.default_rng(20261251))
print(f"next year's active return: {mean:.4f} +- {sd:.4f}, 90% {predictive_interval(post_mean, post_sd, tracking_error, 0.90)}")
print(f"P(next year above the 1.5% fee) {stats.norm.sf(0.015, mean, sd):.3f}; P(9 or more hits next year) {pmf[9:].sum():.3f}")
print(f"posterior predictive p-value of {hits} hits: {ppc_pvalue(hits, replicated):.4f}")
