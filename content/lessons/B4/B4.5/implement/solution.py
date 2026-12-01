import numpy as np
from scipy import stats


def approx_power(edge, sd, n, alpha=0.05):
    """Normal approximation to the power of a two-sided one-sample test of a mean, for a true mean of `edge`."""
    critical = stats.norm.ppf(1 - alpha / 2)
    shift = edge * np.sqrt(n) / sd          # where the test statistic is centred when the edge is real
    return float(stats.norm.cdf(shift - critical) + stats.norm.cdf(-shift - critical))


def simulated_power(edge, sd, n, alpha, trials, rng):
    """Share of `trials` simulated normal records, one per row, whose two-sided t-test rejects at `alpha`."""
    records = rng.normal(edge, sd, size=(trials, n))
    pvalues = stats.ttest_1samp(records, 0.0, axis=1).pvalue
    return float((pvalues < alpha).mean())


def months_needed(annual_edge, tracking_error, target=0.8, alpha=0.05):
    """Smallest number of months (at least 2) at which approx_power reaches `target`."""
    edge, sd = annual_edge / 12, tracking_error / np.sqrt(12)
    n = 2
    while approx_power(edge, sd, n, alpha) < target:
        n += 1
    return n


edge, sd = 0.02 / 12, 0.04 / np.sqrt(12)
rng = np.random.default_rng(20261201)
print(f"36 months: approximate power {approx_power(edge, sd, 36):.3f}, "
      f"simulated {simulated_power(edge, sd, 36, 0.05, 20_000, rng):.3f}")
print("months for 80% power:", months_needed(0.02, 0.04))
