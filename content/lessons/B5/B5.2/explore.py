# Explore: making each path count. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy import stats

rng = np.random.default_rng(20261216)

# Camille's upside note: pays max(G - 1, 0) with G = exp(0.05 + 0.18 Z); its exact value is known
M, S = 0.05, 0.18
exact_note = np.exp(M + S**2 / 2) * stats.norm.cdf(M / S + S) - stats.norm.cdf(M / S)


def payoff(z):
    return np.maximum(np.exp(M + S * z) - 1, 0.0)


def growth(z):
    return np.exp(M + S * z)


n = 200_000
z = rng.standard_normal(n)
plain = payoff(z)
pairs = (payoff(z[: n // 2]) + payoff(-z[: n // 2])) / 2          # the same number of payoff evaluations
g = growth(z)
gamma = np.cov(plain, g)[0, 1] / np.var(g, ddof=1)
adjusted = plain - gamma * (g - np.exp(M + S**2 / 2))
for name, values in (("plain", plain), ("antithetic", pairs), ("control variate", adjusted)):
    print(f"{name:16s} {values.mean():.5f}  se {values.std(ddof=1) / np.sqrt(len(values)):.6f}   (exact {exact_note:.5f})")

# The balanced sleeve: four USD funds, daily NAV returns, a 1.25% loss
navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
returns = navs[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change().dropna()
weights = np.array([0.40, 0.15, 0.35, 0.10])
mean, cov = returns.mean().to_numpy(), returns.cov().to_numpy()
L = np.linalg.cholesky(cov)
loss = 0.0125
a = L.T @ weights
c = (-loss - weights @ mean) / np.linalg.norm(a)
exact_p = stats.norm.cdf(c)                                         # the normal model's exact answer

m = 100_000
plain_hits = ((mean + rng.standard_normal((m, 4)) @ L.T) @ weights <= -loss).astype(float)
delta = c * a / np.linalg.norm(a)                                    # the most likely point of the loss region
zs = rng.standard_normal((m, 4)) + delta
hits = (mean + zs @ L.T) @ weights <= -loss
weighted = hits * np.exp(-zs @ delta + delta @ delta / 2)
print(f"exact {exact_p:.6f}; plain {plain_hits.mean():.6f} se {plain_hits.std(ddof=1) / np.sqrt(m):.2e}; "
      f"importance {weighted.mean():.6f} se {weighted.std(ddof=1) / np.sqrt(m):.2e}")
