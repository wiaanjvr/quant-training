import numpy as np
import pandas as pd


def mad(x):
    """Median absolute deviation, scaled to the standard deviation for normal data."""
    return 1.4826 * np.median(np.abs(x - np.median(x)))


def robust_correlation(x, y):
    """Gnanadesikan-Kettenring correlation with the MAD as the scale: robust to up to half the data being bad."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    x_std = (x - np.median(x)) / mad(x)
    y_std = (y - np.median(y)) / mad(y)
    plus, minus = mad(x_std + y_std) ** 2, mad(x_std - y_std) ** 2
    return float((plus - minus) / (plus + minus))


feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
feed_pair = feed.pivot(index="date", columns="ticker", values="close")[["AMM", "GRB"]].pct_change(fill_method=None).dropna()
prices = pd.read_csv("prices.csv", parse_dates=["date"])
clean_pair = prices.pivot(index="date", columns="ticker", values="close")[["AMM", "GRB"]].pct_change().loc[feed_pair.index]

pearson_feed = feed_pair["AMM"].corr(feed_pair["GRB"])
pearson_clean = clean_pair["AMM"].corr(clean_pair["GRB"])
robust_feed = robust_correlation(feed_pair["AMM"], feed_pair["GRB"])
robust_clean = robust_correlation(clean_pair["AMM"], clean_pair["GRB"])
FINDINGS = {
    "pearson_feed": float(pearson_feed),
    "pearson_clean": float(pearson_clean),
    "robust_feed": robust_feed,
    "robust_clean": robust_clean,
    "robust_moves_less": abs(robust_feed - robust_clean) < abs(pearson_feed - pearson_clean),
    "advice": "Run the robust correlation beside Pearson's every night and investigate any pair where they diverge; a "
              "large gap usually means a bad print, but on clean data it can also mean real crash days.",
}
print(FINDINGS)
