import numpy as np
import pandas as pd


def zscores(returns):
    """Each return's distance from the mean, in standard deviations. Missing returns stay missing."""
    return (returns - returns.mean()) / returns.std()


def mad_scores(returns):
    """Each return's distance from the median, in robust standard deviations (1.4826 x MAD).

    Raises ValueError if the median absolute deviation is zero.
    """
    centre = returns.median()
    mad = (returns - centre).abs().median()
    if mad == 0:
        raise ValueError("the median absolute deviation is zero: there is no spread to measure against")
    return (returns - centre) / (1.4826 * mad)


def winsorise(returns, lower=0.01, upper=0.99):
    """A new Series with returns below the `lower` quantile and above the `upper` quantile pulled in to them."""
    return returns.clip(lower=returns.quantile(lower), upper=returns.quantile(upper))


def trimmed_mean(returns, proportion=0.05):
    """Mean of the non-missing returns after discarding int(proportion * n) values from each end."""
    values = np.sort(returns.dropna().to_numpy())
    n = len(values)
    k = int(proportion * n)
    return float(values[k:n - k].mean())


# Try your functions here. Run executes this file; Submit assesses the functions.
feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
closes = feed.pivot(index="date", columns="ticker", values="close")
returns = closes / closes.shift(1) - 1
sbt = returns["SBT"]

print("mean", round(sbt.mean(), 5), "| trimmed mean", round(trimmed_mean(sbt), 5), "| median", round(sbt.median(), 5))
print("standard deviation", round(sbt.std(), 4), "| robust", round(1.4826 * (sbt - sbt.median()).abs().median(), 4))
print(pd.DataFrame({"return": sbt, "z": zscores(sbt), "robust": mad_scores(sbt)}).loc["2025-12-10":"2025-12-15"].round(2))
