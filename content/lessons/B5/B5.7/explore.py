# Explore: three bad prints in a vendor's feed. Nothing here is graded.
import numpy as np
import pandas as pd

feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
closes = feed.pivot(index="date", columns="ticker", values="close")
returns = closes.pct_change(fill_method=None).iloc[1:]       # daily simple returns; a gap leaves NaN, not a fill

amm = returns["AMM"].dropna()
print(f"AMM on the feed: {len(amm)} returns, mean {amm.mean():.4f}, largest {amm.max():.2f}, smallest {amm.min():.2f}")
print(f"AMM annualised volatility (sample sd x sqrt(252)): {amm.std() * np.sqrt(252):.2f}")

weights = np.full(12, 1 / 12)
book_vol = np.sqrt(weights @ returns.cov().to_numpy() @ weights * 252)
print(f"Equal-weighted book of the twelve: volatility {book_vol:.2f} a year")


def mad(x):
    """Median absolute deviation, scaled to match the standard deviation for normal data."""
    x = np.asarray(x, dtype=float)
    return 1.4826 * np.median(np.abs(x - np.median(x)))
