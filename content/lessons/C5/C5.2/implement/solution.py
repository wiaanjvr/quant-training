import cvxpy as cp
import numpy as np
import pandas as pd
from scipy.optimize import linprog


def sharpe_ratio(weights, mu, cov, rf):
    """Ex-ante Sharpe ratio of a Series of weights, annual inputs."""
    w = weights[mu.index].to_numpy(dtype=float)
    S = cov.loc[mu.index, mu.index].to_numpy(dtype=float)
    return float((w @ mu.to_numpy() - rf) / np.sqrt(w @ S @ w))


def min_variance_weights(cov, cap=1.0):
    """Long-only, capped minimum-variance weights."""
    S = cov.to_numpy(dtype=float)
    w = cp.Variable(len(S))
    cp.Problem(cp.Minimize(cp.quad_form(w, cp.psd_wrap(S))), [cp.sum(w) == 1, w >= 0, w <= cap]).solve()
    return pd.Series(np.clip(w.value, 0.0, cap), index=cov.index)


def max_sharpe_weights(mu, cov, rf, cap=1.0):
    """Long-only, capped maximum-Sharpe weights by the y-transform: min y'Sy s.t. (mu - rf)'y = 1."""
    m = mu.to_numpy(dtype=float)
    S = cov.loc[mu.index, mu.index].to_numpy(dtype=float)
    n = len(m)
    best = linprog(-m, A_eq=np.ones((1, n)), b_eq=[1.0], bounds=[(0, cap)] * n, method="highs")
    if -best.fun <= rf:
        raise ValueError(f"no allowed portfolio expects more than rf = {rf}: there is no maximum-Sharpe portfolio")
    y = cp.Variable(n)
    cp.Problem(cp.Minimize(cp.quad_form(y, cp.psd_wrap(S))), [(m - rf) @ y == 1, y >= 0, y <= cap * cp.sum(y)]).solve()
    w = np.clip(y.value / y.value.sum(), 0.0, cap)
    return pd.Series(w / w.sum(), index=mu.index)


def tangency_sensitivity(mu, cov, rf):
    """d w_i / d mu_j for the unconstrained tangency w = x / 1'x, x = Sigma^-1 (mu - rf 1)."""
    S = cov.loc[mu.index, mu.index].to_numpy(dtype=float)
    n = len(S)
    x = np.linalg.solve(S, mu.to_numpy(dtype=float) - rf)
    w = x / x.sum()
    J = (np.eye(n) - np.outer(w, np.ones(n))) @ np.linalg.solve(S, np.eye(n)) / x.sum()
    return pd.DataFrame(J, index=mu.index, columns=mu.index)


funds = ["MWEI", "HAEF", "SGBE", "KGLD"]
mu = pd.read_csv("capital_market_assumptions.csv").set_index("fund")["expected_return"].reindex(funds)
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
cov = nav[funds].pct_change().iloc[1:].cov() * 252
rf = 0.03303

low = min_variance_weights(cov)
best = max_sharpe_weights(mu, cov, rf)
print("minimum variance", low.round(4).to_dict(), round(sharpe_ratio(low, mu, cov, rf), 4))
print("maximum Sharpe", best.round(4).to_dict(), round(sharpe_ratio(best, mu, cov, rf), 4))
print("d w / d mu_HAEF", tangency_sensitivity(mu, cov, rf)["HAEF"].round(1).to_dict())
