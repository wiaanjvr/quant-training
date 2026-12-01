# The Goldfarb sleeve: covariance, mandate_portfolio, kkt_multipliers, then SLEEVE, CAPPED_VOL, UNCAPPED_VOL, AT_CAP,
# CAP_PRICE and CAP_PRICE_CHECK, to Naledi's specification.
import numpy as np
import pandas as pd
from scipy.optimize import minimize

TICKERS = ["ALD", "ARDM", "BMH", "BSA", "CGP", "ELB", "FEL", "KMP", "KSC", "LDR", "MMU", "NGB", "OKG", "QLN", "TMH", "WRH"]
CAP = 0.10


def covariance(prices, tickers):
    """252 times the sample covariance (ddof=1) of simple daily returns, in the order of tickers."""
    closes = prices.pivot(index="date", columns="ticker", values="close")[tickers]
    return closes.pct_change(fill_method=None).iloc[1:].cov().to_numpy() * 252


def _polish(weights, cov, cap, tol=1e-6):
    """Keep the solver's active set and solve the equality conditions exactly for the free weights and lambda."""
    capped, excluded = weights >= cap - tol, weights <= tol
    free = np.flatnonzero(~capped & ~excluded)
    k = len(free)
    system = np.zeros((k + 1, k + 1))
    system[:k, :k] = 2 * cov[np.ix_(free, free)]
    system[:k, k] = -1.0
    system[k, :k] = 1.0
    rhs = np.zeros(k + 1)
    rhs[:k] = -2 * cov[np.ix_(free, np.flatnonzero(capped))].sum(axis=1) * cap
    rhs[k] = 1 - cap * capped.sum()
    solution = np.linalg.solve(system, rhs)
    polished = np.where(capped, cap, 0.0)
    polished[free] = solution[:k]
    return polished


def mandate_portfolio(cov, cap):
    """Minimum variance, fully invested, 0 <= w <= cap: SLSQP with a tight tolerance, then polished."""
    n = len(cov)
    result = minimize(lambda w: w @ cov @ w, np.full(n, 1 / n), jac=lambda w: 2 * cov @ w, method="SLSQP",
                      bounds=[(0.0, cap)] * n,
                      constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones(n)}],
                      options={"ftol": 1e-12, "maxiter": 1000})
    return _polish(result.x, cov, cap)


def kkt_multipliers(weights, cov, cap, tol=1e-6):
    """(lambda, cap multipliers, floor multipliers) from the KKT conditions at weights."""
    weights = np.asarray(weights, dtype=float)
    marginal = 2 * cov @ weights
    capped, excluded = weights >= cap - tol, weights <= tol
    free = ~capped & ~excluded
    budget = float(marginal[free].mean())
    caps = np.where(capped, budget - marginal, 0.0)
    floors = np.where(excluded, marginal - budget, 0.0)
    if (caps < -tol).any() or (floors < -tol).any():
        raise ValueError("the KKT conditions fail: these weights are not an optimum")
    return budget, caps, floors


cov = covariance(pd.read_csv("prices.csv"), TICKERS)
SLEEVE = mandate_portfolio(cov, CAP)
uncapped = mandate_portfolio(cov, 1.0)
CAPPED_VOL = float(np.sqrt(SLEEVE @ cov @ SLEEVE))
UNCAPPED_VOL = float(np.sqrt(uncapped @ cov @ uncapped))
AT_CAP = sorted(t for t, w in zip(TICKERS, SLEEVE) if w >= CAP - 1e-6)
budget, caps, floors = kkt_multipliers(SLEEVE, cov, CAP)
CAP_PRICE = -float(caps.sum())
variance = lambda w: float(w @ cov @ w)
CAP_PRICE_CHECK = (variance(mandate_portfolio(cov, 0.101)) - variance(mandate_portfolio(cov, 0.099))) / 0.002

print(f"Volatility {UNCAPPED_VOL:.4%} without the cap, {CAPPED_VOL:.4%} with it")
print("At the cap:", AT_CAP)
print({t: round(m, 5) for t, m in zip(TICKERS, caps) if m > 0})
print(f"Price of the caps: {CAP_PRICE:.6f} from the multipliers, {CAP_PRICE_CHECK:.6f} by re-solving")
