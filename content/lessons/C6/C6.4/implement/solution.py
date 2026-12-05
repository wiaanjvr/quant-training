import numpy as np


def correlated_returns(cov, horizon, n, rng):
    """n scenarios of horizon-day returns, normal with mean zero and covariance horizon x cov (Cholesky)."""
    factor = np.linalg.cholesky(np.asarray(cov, dtype=float))
    draws = rng.standard_normal((n, factor.shape[0]))
    return np.sqrt(horizon) * draws @ factor.T


def note_payoff(spot_ratio, coupon, barrier):
    """Coupon plus the notional, or plus the share's performance below the barrier, per unit of notional."""
    payoff = coupon + np.where(np.asarray(spot_ratio) >= barrier, 1.0, spot_ratio)
    return float(payoff) if np.ndim(spot_ratio) == 0 else payoff


def linear_mc_var(values, cov, horizon, confidence, n, rng):
    """Simulated VaR (positive money) of linear holdings over the horizon."""
    pnl = correlated_returns(cov, horizon, n, rng) @ np.asarray(values, dtype=float)
    return float(-np.quantile(pnl, 1 - confidence))


cov = np.array([[1.44e-4, 3.0e-5, 6.48e-5], [3.0e-5, 2.5e-5, 1.35e-5], [6.48e-5, 1.35e-5, 8.1e-5]])
rng = np.random.default_rng(20261213)
print(np.cov(correlated_returns(cov, 21, 200_000, rng), rowvar=False) / 21)
print(note_payoff(np.array([0.80, 0.75, 0.70]), 0.09, 0.75))
print(linear_mc_var([4e6, 3e6, 2e6], cov, 21, 0.99, 200_000, rng))
