# Assessment: where the extra half per cent came from.
import numpy as np
import pandas as pd

FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]
WEIGHTS = np.array([0.40, 0.15, 0.35, 0.10])


def log_growth(returns):
    """Continuously compounded growth a year: 252 times the mean of ln(1 + r), per column."""
    growth = 252 * np.log1p(np.asarray(returns, dtype=float)).mean(axis=0)
    return float(growth) if np.ndim(growth) == 0 else growth


def portfolio_returns(weights, returns):
    """Daily returns of a portfolio rebalanced to fixed weights every day."""
    return np.asarray(returns, dtype=float) @ np.asarray(weights, dtype=float)


def volatility_drag(returns):
    """Average simple return a year less log growth: Jensen's gap for the concave ln(1 + r)."""
    return 252 * np.asarray(returns, dtype=float).mean(axis=0) - log_growth(returns)


def diversification_return(weights, returns):
    """g_p - sum w_i g_i. ln is concave, so for long-only weights adding to one it is never negative."""
    weights = np.asarray(weights, dtype=float)
    return float(log_growth(portfolio_returns(weights, returns)) - weights @ log_growth(returns))


def diversification_estimate(weights, returns):
    """Second order: half of 252 (sum w_i s_i^2 - s_p^2), sample variances; variance is convex in the weights."""
    weights, returns = np.asarray(weights, dtype=float), np.asarray(returns, dtype=float)
    funds = returns.var(axis=0, ddof=1)
    portfolio = portfolio_returns(weights, returns).var(ddof=1)
    return float(0.5 * 252 * (weights @ funds - portfolio))


navs = pd.read_csv("fund_prices.csv").pivot(index="date", columns="fund_id", values="nav")[FUNDS]
R = navs.pct_change(fill_method=None).iloc[1:].to_numpy()

FLAGSHIP_DIVERSIFICATION = diversification_return(WEIGHTS, R)
FLAGSHIP_ESTIMATE = diversification_estimate(WEIGHTS, R)
DRAG = dict(zip(FUNDS, volatility_drag(R).tolist()))

print(f"Diversification return {FLAGSHIP_DIVERSIFICATION:.4%} a year; estimate {FLAGSHIP_ESTIMATE:.4%}")
print({fund: round(drag, 4) for fund, drag in DRAG.items()})
