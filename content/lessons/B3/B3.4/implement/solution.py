import math

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
import seaborn as sns

level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = level.pct_change().iloc[1:]
THRESHOLD = returns.loc["2024-03-12"]     # the loss of 12 March 2024


def normal_tail(returns, threshold):
    """P(X <= threshold) under a normal with the sample mean and standard deviation (ddof=1) of returns."""
    r = np.asarray(returns, dtype=float)
    return float(stats.norm(r.mean(), r.std(ddof=1)).cdf(threshold))


def t_tail(returns, threshold):
    """P(X <= threshold) under a Student t fitted to returns with scipy.stats.t.fit."""
    df, loc, scale = stats.t.fit(np.asarray(returns, dtype=float))
    return float(stats.t.cdf(threshold, df, loc, scale))


def empirical_tail(returns, threshold):
    """Share of returns at or below threshold."""
    return float((np.asarray(returns, dtype=float) <= threshold).mean())


def return_period_years(p):
    """Once in how many years a day with daily probability p occurs, with 252 trading days a year."""
    if p == 0:
        return math.inf
    return 1 / (252 * p)


print(f"Threshold: {THRESHOLD:.4%} (12 March 2024)")
for name, model in [("normal", normal_tail), ("Student t", t_tail), ("record", empirical_tail)]:
    p = model(returns, THRESHOLD)
    print(f"{name:>10}: P = {p:.2e}, once in {return_period_years(p):,.1f} years")

fig, ax = plt.subplots(figsize=(8, 4))
sns.histplot(returns, stat="density", bins=60, ax=ax)
x = np.linspace(returns.min(), returns.max(), 400)
ax.plot(x, stats.norm(returns.mean(), returns.std(ddof=1)).pdf(x), label="fitted normal")
ax.axvline(THRESHOLD, linestyle="--", color="firebrick", label="12 March 2024")
ax.set_xlabel("Daily return")
ax.set_title("Index daily returns against the fitted normal")
ax.legend()
