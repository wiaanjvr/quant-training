import numpy as np
from scipy import stats


def agreement(scores_a, scores_b, level=0.95):
    """Spearman's rank correlation of two sets of scores and its Fisher interval: (r, low, high)."""
    r = stats.spearmanr(scores_a, scores_b).statistic
    half = stats.norm.ppf(1 - (1 - level) / 2) / np.sqrt(len(scores_a) - 3)
    return float(r), float(np.tanh(np.arctanh(r) - half)), float(np.tanh(np.arctanh(r) + half))


a = [7, 4, 9, 6, 6, 3, 8, 5, 7, 2, 9, 4]
b = [68, 52, 81, 49, 70, 30, 77, 58, 61, 35, 74, 40]
print(agreement(a, b))
