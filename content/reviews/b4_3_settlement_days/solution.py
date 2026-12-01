import numpy as np
from scipy import stats


def average_with_range(days, level=0.95):
    """Sample mean and two-sided t-interval (mean, low, high) for the true average settlement time."""
    x = np.asarray(days, dtype=float)
    half = stats.t.ppf(1 - (1 - level) / 2, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return float(x.mean()), float(x.mean() - half), float(x.mean() + half)


trades = [2.1, 2.4, 1.9, 2.6, 2.2, 3.1, 2.0, 2.3, 2.8, 1.8, 2.5, 2.2, 2.9, 2.4, 2.1]
print(average_with_range(trades))
