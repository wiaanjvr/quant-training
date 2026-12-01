# Assessment: the price of five per cent.
import numpy as np
import pandas as pd
from scipy.optimize import minimize

FUNDS = ["MWEI", "SGBE", "KGLD"]
MU = np.array([0.07, 0.04, 0.045])     # research's expected returns, decimals a year


def fund_covariance(fund_prices, funds):
    """252 times the sample covariance (ddof=1) of simple daily returns of net asset values."""
    navs = fund_prices.pivot(index="date", columns="fund_id", values="nav")[funds]
    return navs.pct_change(fill_method=None).iloc[1:].cov().to_numpy() * 252


def efficient_portfolio(mu, cov, target):
    """Least variance, fully invested, long-only, expected return at least target (SLSQP, tight tolerance)."""
    mu = np.asarray(mu, dtype=float)
    if target > mu.max():
        raise ValueError("no long-only portfolio can reach this target")
    n = len(mu)
    constraints = [{"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones(n)},
                   {"type": "ineq", "fun": lambda w: mu @ w - target, "jac": lambda w: mu}]
    result = minimize(lambda w: w @ cov @ w, np.full(n, 1 / n), jac=lambda w: 2 * cov @ w, method="SLSQP",
                      bounds=[(0.0, None)] * n, constraints=constraints, options={"ftol": 1e-15, "maxiter": 1000})
    return result.x


def kkt_report(weights, mu, cov, target, tol=1e-6):
    """(lambda, gamma, floor multipliers): 2 cov w = lambda 1 + gamma mu + floors, gamma >= 0, floors >= 0."""
    weights, mu = np.asarray(weights, dtype=float), np.asarray(mu, dtype=float)
    marginal = 2 * cov @ weights
    excluded = weights <= tol
    free = ~excluded
    if mu @ weights > target + tol:
        budget, price = float(marginal[free].mean()), 0.0
    else:
        design = np.column_stack([np.ones(free.sum()), mu[free]])
        budget, price = (float(v) for v in np.linalg.lstsq(design, marginal[free], rcond=None)[0])
    floors = np.where(excluded, marginal - budget - price * mu, 0.0)
    if price < -tol or (floors < -tol).any():
        raise ValueError("the KKT conditions fail: these weights are not an optimum")
    return budget, price, floors


def frontier_slope(mu, cov, target, h):
    """d(least variance)/d(target), by re-solving either side of the target."""
    least = lambda t: float(efficient_portfolio(mu, cov, t) @ cov @ efficient_portfolio(mu, cov, t))
    return (least(target + h) - least(target - h)) / (2 * h)


cov = fund_covariance(pd.read_csv("fund_prices.csv"), FUNDS)
ABIODUN = efficient_portfolio(MU, cov, 0.05)
ABIODUN_VOL = float(np.sqrt(ABIODUN @ cov @ ABIODUN))
RETURN_PRICE = kkt_report(ABIODUN, MU, cov, 0.05)[1]
VOL_PER_POINT = 0.01 * RETURN_PRICE / (2 * ABIODUN_VOL)      # d sigma / dt = (dV / dt) / (2 sigma)
CAUTIOUS = efficient_portfolio(MU, cov, 0.04)

print("5% target:", dict(zip(FUNDS, ABIODUN.round(4))), f"volatility {ABIODUN_VOL:.4%}")
print(f"gamma {RETURN_PRICE:.4f} (re-solving: {frontier_slope(MU, cov, 0.05, 1e-4):.4f}), {VOL_PER_POINT:.4f} of volatility per point")
print("4% target:", dict(zip(FUNDS, CAUTIOUS.round(4))), "expected return", round(float(MU @ CAUTIOUS), 4))
