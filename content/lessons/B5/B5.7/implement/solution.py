import numpy as np
import pandas as pd


def mad_scale(x):
    """Median absolute deviation from the median, scaled to equal the standard deviation for normal data."""
    x = np.asarray(x, dtype=float)
    return float(1.4826 * np.median(np.abs(x - np.median(x))))


def huber_location(x, k=1.345):
    """Huber M-estimate of location with the scale fixed at the MAD, by iteratively reweighted least squares."""
    x = np.asarray(x, dtype=float)
    scale = mad_scale(x)
    mu = np.median(x)
    if scale == 0:
        return float(mu)
    for _ in range(1000):
        weights = np.minimum(1.0, k * scale / np.maximum(np.abs(x - mu), 1e-300))
        new = np.sum(weights * x) / np.sum(weights)
        if abs(new - mu) < 1e-12 * scale:
            return float(new)
        mu = new
    return float(mu)


def ledoit_wolf(returns):
    """Ledoit-Wolf shrinkage of the sample covariance (on n) towards the average variance times the identity."""
    X = np.asarray(returns, dtype=float)
    n, p = X.shape
    Xc = X - X.mean(axis=0)
    S = Xc.T @ Xc / n
    average_variance = np.trace(S) / p
    target = average_variance * np.eye(p)
    d2 = np.sum((S - target) ** 2) / p
    b2bar = sum(np.sum((np.outer(row, row) - S) ** 2) for row in Xc) / (n**2 * p)
    delta = 0.0 if d2 == 0.0 else min(b2bar, d2) / d2
    return delta * target + (1 - delta) * S, float(delta)


feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
amm = feed.pivot(index="date", columns="ticker", values="close")["AMM"].pct_change(fill_method=None).dropna()
print(f"AMM on the feed: mean {amm.mean():.5f}, Huber {huber_location(amm):.5f}, "
      f"volatility {amm.std() * np.sqrt(252):.3f} (sd) against {mad_scale(amm) * np.sqrt(252):.3f} (MAD)")

prices = pd.read_csv("prices.csv", parse_dates=["date"])
recent = prices.pivot(index="date", columns="ticker", values="close").pct_change().dropna().iloc[-40:]
shrunk, delta = ledoit_wolf(recent)
print(f"60 shares, 40 days: condition number {np.linalg.cond(np.cov(recent, rowvar=False)):.3g} (sample), "
      f"{np.linalg.cond(shrunk):.1f} (Ledoit-Wolf), shrinkage {delta:.3f}")
