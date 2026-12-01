import numpy as np
import pandas as pd
from scipy import stats

level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = level.pct_change().iloc[1:]
THRESHOLD = returns.loc["2024-03-12"]


def prob_at_least(k, p, days):
    """P(K >= k) for a binomial count of `days` independent days with probability `p` each."""
    return float(stats.binom(days, p).sf(k - 1))


def poisson_at_least(k, rate):
    """P(N >= k) for a Poisson count with mean `rate`."""
    return float(stats.poisson(rate).sf(k - 1))


def loss_quantile(returns, q, model):
    """The q quantile of a day's return under a fitted normal, a fitted t, or the record."""
    r = np.asarray(returns, dtype=float)
    if model == "normal":
        return float(stats.norm(r.mean(), r.std(ddof=1)).ppf(q))
    if model == "t":
        return float(stats.t(*stats.t.fit(r)).ppf(q))
    if model == "empirical":
        return float(np.quantile(r, q))
    raise ValueError(f"unknown model {model!r}: use 'normal', 't' or 'empirical'")


def outlier_excess(returns, z):
    """(observed, expected): days more than z sample standard deviations from the mean, and a normal's expectation."""
    r = np.asarray(returns, dtype=float)
    scores = (r - r.mean()) / r.std(ddof=1)
    return int((np.abs(scores) > z).sum()), float(len(r) * 2 * stats.norm.sf(z))


r = returns.to_numpy()
p_normal = stats.norm(r.mean(), r.std(ddof=1)).cdf(THRESHOLD)
p_t = stats.t(*stats.t.fit(r)).cdf(THRESHOLD)
print(f"P(3 or more in 782): normal {prob_at_least(3, p_normal, 782):.2e}, t {prob_at_least(3, p_t, 782):.3f}")
print(f"Poisson check (t): {poisson_at_least(3, 782 * p_t):.3f}")
for q in (0.01, 0.001):
    print(f"{q:.1%} quantile:", ", ".join(f"{m} {loss_quantile(r, q, m):.2%}" for m in ("normal", "t", "empirical")))
for z in (3, 4):
    observed, expected = outlier_excess(r, z)
    print(f"|z| > {z}: {observed} days observed, {expected:.2f} expected under a normal")
