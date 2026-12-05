# Explore: what a hurdle and a sample can and cannot do, before any data is opened. Nothing here is graded.
import numpy as np
from scipy import stats


def simulate_best_t(variations, months, true_ic, ic_sd, rng, studies=4000):
    """For each of `studies` imaginary studies, draw `months` monthly ICs for each of `variations` versions of a
    signal (normal, mean `true_ic`, standard deviation `ic_sd`) and keep the largest |t| of the study."""
    ics = rng.normal(true_ic, ic_sd, size=(studies, variations, months))
    t = ics.mean(axis=2) / (ics.std(axis=2, ddof=1) / np.sqrt(months))
    return np.abs(t).max(axis=1)


rng = np.random.default_rng(20261202)
best = simulate_best_t(variations=1, months=65, true_ic=0.0, ic_sd=0.05, rng=rng)
share_single = (best > 1.96).mean()
print(f"One worthless signal, 65 months: |t| > 1.96 in {share_single:.3f} of studies")

hurdle_30 = stats.norm.ppf(1 - 0.05 / 60)       # Bonferroni, 30 two-sided tests at 5% overall
print(f"The hurdle for 30 variations: {hurdle_30:.3f}")
