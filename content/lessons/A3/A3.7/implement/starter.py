import numpy as np
import pandas as pd


def zscores(returns):
    """Each return's distance from the mean, in standard deviations. Missing returns stay missing."""
    # Replace the line below.
    return returns


def mad_scores(returns):
    """Each return's distance from the median, in robust standard deviations (1.4826 x MAD).

    Raises ValueError if the median absolute deviation is zero.
    """
    return returns


def winsorise(returns, lower=0.01, upper=0.99):
    """A new Series with returns below the `lower` quantile and above the `upper` quantile pulled in to them."""
    return returns


def trimmed_mean(returns, proportion=0.05):
    """Mean of the non-missing returns after discarding int(proportion * n) values from each end."""
    return 0.0


# Try your functions here. Run executes this file; Submit assesses the functions.
feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
closes = feed.pivot(index="date", columns="ticker", values="close")
returns = closes / closes.shift(1) - 1
sbt = returns["SBT"]

print("mean", round(sbt.mean(), 5), "| trimmed mean", trimmed_mean(sbt), "| median", round(sbt.median(), 5))
print(zscores(sbt).loc["2025-12-10":"2025-12-15"])
