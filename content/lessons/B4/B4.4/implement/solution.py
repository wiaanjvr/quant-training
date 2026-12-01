import numpy as np
import pandas as pd
from scipy import stats


def one_sample_t(x, mu0=0.0):
    """Two-sided one-sample t-test of H0: mean = mu0. Returns (t, p)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    t = (x.mean() - mu0) / (x.std(ddof=1) / np.sqrt(n))
    return float(t), float(2 * stats.t.sf(abs(t), n - 1))


def welch_t(x, y):
    """Two-sided Welch test of H0: mean(x) = mean(y), unequal variances. Returns (t, df, p)."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    se2_x, se2_y = x.var(ddof=1) / len(x), y.var(ddof=1) / len(y)      # squared standard errors
    t = (x.mean() - y.mean()) / np.sqrt(se2_x + se2_y)
    df = (se2_x + se2_y) ** 2 / (se2_x**2 / (len(x) - 1) + se2_y**2 / (len(y) - 1))
    return float(t), float(df), float(2 * stats.t.sf(abs(t), df))


prices = pd.read_csv("fund_prices.csv", parse_dates=["date"])
haef = prices[prices["fund_id"] == "HAEF"].set_index("date")["nav"].pct_change()
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
active = (haef - index).dropna()
t, p = one_sample_t(active)
print(f"HAEF daily active return: mean {active.mean():.6f}, t = {t:.3f}, two-sided p = {p:.3f}")
