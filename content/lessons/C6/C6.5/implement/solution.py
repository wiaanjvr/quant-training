import numpy as np
import pandas as pd
from scipy import stats


def term(count, probability):
    """count x log(probability), with 0 log 0 = 0."""
    return count * np.log(probability) if count > 0 else 0.0


def expected_shortfall(returns, confidence):
    """Minus the mean of the returns at or below the VaR quantile: a positive loss."""
    if not 0 < confidence < 1:
        raise ValueError(f"confidence must be strictly between 0 and 1, not {confidence}")
    r = np.asarray(returns, dtype=float)
    quantile = np.quantile(r, 1 - confidence)
    return float(-r[r <= quantile].mean())


def binomial_tail(n, x, confidence):
    """P(X >= x) for X ~ Binomial(n, 1 - confidence): the one-sided p-value for too many exceedances."""
    return float(stats.binom.sf(x - 1, n, 1 - confidence))


def kupiec(n, x, confidence):
    """Kupiec's proportion-of-failures likelihood ratio and its chi-square(1) p-value."""
    if n <= 0 or not 0 <= x <= n:
        raise ValueError(f"need n > 0 and 0 <= x <= n, not n={n}, x={x}")
    p, phat = 1 - confidence, x / n
    lr = -2 * ((term(n - x, 1 - p) + term(x, p)) - (term(n - x, 1 - phat) + term(x, phat)))
    return float(lr), float(stats.chi2.sf(lr, 1))


def christoffersen(exceedances):
    """Christoffersen's independence likelihood ratio and its chi-square(1) p-value."""
    flags = np.asarray(exceedances, dtype=int)
    before, after = flags[:-1], flags[1:]
    n00, n01 = int(((before == 0) & (after == 0)).sum()), int(((before == 0) & (after == 1)).sum())
    n10, n11 = int(((before == 1) & (after == 0)).sum()), int(((before == 1) & (after == 1)).sum())
    pi = (n01 + n11) / (len(flags) - 1)
    pi01 = n01 / (n00 + n01) if n00 + n01 else 0.0
    pi11 = n11 / (n10 + n11) if n10 + n11 else 0.0
    restricted = term(n00 + n10, 1 - pi) + term(n01 + n11, pi)
    free = term(n00, 1 - pi01) + term(n01, pi01) + term(n10, 1 - pi11) + term(n11, pi11)
    lr = -2 * (restricted - free)
    return float(lr), float(stats.chi2.sf(lr, 1))


levels = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = levels.pct_change().iloc[1:]
print("ES 95%", round(expected_shortfall(returns, 0.95), 4), "ES 99%", round(expected_shortfall(returns, 0.99), 4))
print("4 in 12:", round(binomial_tail(12, 4, 0.95), 4), kupiec(12, 4, 0.95))
