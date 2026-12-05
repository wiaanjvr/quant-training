import numpy as np


def period_returns(prices, frequency):
    """Simple returns from the last close of each day, week (ending Friday) or calendar month, dated by that close."""
    if frequency == "daily":
        closes = prices
    elif frequency == "weekly":
        week = prices.index.to_period("W-FRI")
        closes = prices.groupby(week).tail(1)
    elif frequency == "monthly":
        closes = prices.groupby([prices.index.year, prices.index.month]).tail(1)
    else:
        raise ValueError(f"unknown frequency {frequency!r}")
    return closes.pct_change().iloc[1:]


def annualised_covariance(returns, periods_per_year):
    """Sample covariance (ddof=1) on the rows without gaps, annualised."""
    return returns.dropna().cov() * periods_per_year


def portfolio_volatility(weights, cov):
    """Annualised volatility sqrt(w' Sigma w), with weights matched to the covariance by name."""
    unknown = set(weights.index) - set(cov.index)
    if unknown:
        raise ValueError(f"no covariance for {sorted(unknown)}")
    w = weights.reindex(cov.index, fill_value=0.0).to_numpy(dtype=float)
    return float(np.sqrt(w @ cov.to_numpy() @ w))
