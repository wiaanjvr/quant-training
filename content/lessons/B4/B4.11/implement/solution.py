import numpy as np
import pandas as pd
from scipy import stats


def normal_posterior(prior_mean, prior_sd, estimate, standard_error):
    """Normal prior, normal estimate with known standard error: precisions add, means are precision-weighted."""
    precision = 1 / prior_sd**2 + 1 / standard_error**2
    mean = (prior_mean / prior_sd**2 + estimate / standard_error**2) / precision
    return float(mean), float(precision**-0.5)


def beta_posterior(prior_successes, prior_failures, successes, trials):
    """Beta prior, binomial data: successes add to the first parameter, failures to the second."""
    return prior_successes + successes, prior_failures + trials - successes


def normal_credible(mean, sd, level=0.95):
    """Equal-tailed credible interval of a normal posterior."""
    tail = (1 - level) / 2
    return float(stats.norm.ppf(tail, mean, sd)), float(stats.norm.ppf(1 - tail, mean, sd))


def beta_credible(c, d, level=0.95):
    """Equal-tailed credible interval of a Beta(c, d) posterior."""
    tail = (1 - level) / 2
    return float(stats.beta.ppf(tail, c, d)), float(stats.beta.ppf(1 - tail, c, d))


record = pd.read_csv("kittiwake_record.csv")
active = (record["fund_return"] - record["benchmark_return"]).to_numpy()
years = len(active) / 12
estimate = active.mean() * 12
standard_error = active.std(ddof=1) * np.sqrt(12) / np.sqrt(years)
mean, sd = normal_posterior(0.0, 0.02, estimate, standard_error)
print(f"alpha: record {estimate:.4f} (se {standard_error:.4f}) -> posterior {mean:.4f} (sd {sd:.4f}), 95% {normal_credible(mean, sd)}")
wins, misses = beta_posterior(10, 10, int((active > 0).sum()), len(active))
print(f"hit rate: Beta({wins}, {misses}), mean {wins / (wins + misses):.3f}, 95% {beta_credible(wins, misses)}")
