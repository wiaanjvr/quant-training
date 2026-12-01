import numpy as np
from scipy import stats


def feed_test(old, new):
    """Welch's two-sided test of equal mean daily breaks: (new mean minus old mean, p-value, p < 0.05)."""
    result = stats.ttest_ind(np.asarray(new, dtype=float), np.asarray(old, dtype=float), equal_var=False)
    return float(np.mean(new) - np.mean(old)), float(result.pvalue), bool(result.pvalue < 0.05)


old = [7, 5, 9, 6, 8, 4, 7, 10, 6, 5, 8, 7, 9, 6, 5, 7, 8, 6, 9, 7]
new = [6, 6, 4, 8, 5, 7, 6, 5, 4, 7, 5, 8, 6, 5, 7]
print(feed_test(old, new))
