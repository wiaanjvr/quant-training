# Assessment: where the risk lives, and what if correlations rise.
import numpy as np
import pandas as pd


def risk_contributions(w, Sigma):
    """Each holding's share of the portfolio's variance: w_i (Sigma w)_i / w' Sigma w. They add up to one."""
    w = np.asarray(w, dtype=float)
    marginal = Sigma @ w                       # each holding's covariance with the whole portfolio
    return w * marginal / (w @ marginal)


def stressed_covariance(Sigma, rho):
    """Sigma's variances with every correlation between different holdings set to rho, 0 <= rho <= 1."""
    if not 0.0 <= rho <= 1.0:
        raise ValueError(f"rho must lie between 0 and 1, not {rho}")
    s = np.sqrt(np.diag(Sigma))
    C = np.full(Sigma.shape, float(rho))
    np.fill_diagonal(C, 1.0)
    return C * np.outer(s, s)                  # D C D


def stress_volatilities(w, Sigma, rhos):
    """The portfolio's annualised volatility at each stress level in rhos."""
    w = np.asarray(w, dtype=float)
    return np.array([np.sqrt(w @ stressed_covariance(Sigma, rho) @ w * 252) for rho in rhos])


navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav")
flagship = navs[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change(fill_method=None).iloc[1:]
w = np.array([0.40, 0.15, 0.35, 0.10])
Sigma = flagship.cov().to_numpy()
print("flagship shares of risk:", dict(zip(flagship.columns, risk_contributions(w, Sigma).round(3))))
print("flagship at rho 0, 0.5, 1:", stress_volatilities(w, Sigma, [0.0, 0.5, 1.0]).round(4))

holdings = pd.read_csv("holdings.csv")
account = holdings[holdings["account_id"] == "ACC0053"]
prices = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close")
returns = prices[list(account["ticker"])].pct_change(fill_method=None).iloc[1:]
weights = account["market_value"].to_numpy() / account["market_value"].sum()
shares = risk_contributions(weights, returns.cov().to_numpy())
print("ACC0053 weight and share of risk:", {t: (round(a, 3), round(b, 3)) for t, a, b in zip(account["ticker"], weights, shares)})
