import numpy as np
from scipy import stats


def poisson_fit(counts):
    """Maximum likelihood for a Poisson rate, with its standard error from the observed information."""
    counts = np.asarray(counts, dtype=float)
    rate = counts.mean()
    return {"rate": float(rate), "rate_se": float(np.sqrt(rate / len(counts))),
            "loglik": float(stats.poisson.logpmf(counts, rate).sum())}


print(poisson_fit([2, 0, 1, 3, 1, 4, 2, 0, 2, 1, 5, 2, 1, 0, 3, 2, 1, 2, 3, 2]))
