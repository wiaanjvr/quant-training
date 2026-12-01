# Explore: the flagship balanced portfolio's volatility as a function of its four weights. Nothing here is graded.
import numpy as np
import pandas as pd

funds = ["MWEI", "HAEF", "SGBE", "KGLD"]
w = np.array([0.40, 0.15, 0.35, 0.10])
navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav")[funds]
X = navs.pct_change(fill_method=None).iloc[1:].to_numpy()          # (782, 4): one row per day, one column per fund


def sigma(weights):
    """Annualised volatility of the portfolio's own daily returns (sample standard deviation, ddof=1)."""
    return np.sqrt(252) * (X * weights).sum(axis=1).std(ddof=1)


def analytic_gradient(weights):
    """252 Cov(x_i, x_p) / sigma_p for each fund i: the chain rule through the variance and the square root."""
    p = (X * weights).sum(axis=1)
    centred_p, centred_x = p - p.mean(), X - X.mean(axis=0)
    covariances = (centred_x * centred_p[:, None]).sum(axis=0) / (len(p) - 1)
    return 252 * covariances / sigma(weights)


def partial(i, h=1e-6):
    """Central-difference partial derivative of sigma with respect to weight i."""
    step = np.zeros(4)
    step[i] = h
    return (sigma(w + step) - sigma(w - step)) / (2 * h)


analytic = analytic_gradient(w)
print(f"Volatility {sigma(w):.4%}")
for i, fund in enumerate(funds):
    print(f"{fund}: analytic {analytic[i]:+.5f}, central difference {partial(i):+.5f}")

# One holding of 1,000 shares at a USD price p, converted at s rand per dollar.
q = 1_000
V = lambda p, s: q * p * s
