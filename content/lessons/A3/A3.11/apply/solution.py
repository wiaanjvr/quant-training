import numpy as np
import pandas as pd
from scipy import stats
from scipy.interpolate import interp1d


def daily_returns(valuations):
    """The portfolio's return each day after the first, with the family's flows removed, indexed by date."""
    frame = valuations.copy()
    frame["date"] = pd.to_datetime(frame["date"])
    frame = frame.set_index("date")
    returns = (frame["value"] - frame["flow"]) / frame["value"].shift(1) - 1
    return returns.iloc[1:].rename("return")


def time_weighted_return(valuations):
    """Annualised time-weighted return over the whole history (365-day year)."""
    growth = (1 + daily_returns(valuations)).prod()
    dates = pd.to_datetime(valuations["date"])
    days = (dates.iloc[-1] - dates.iloc[0]).days
    return growth ** (365 / days) - 1


def return_profile(returns, threshold=-0.03):
    """Summary statistics and three estimates of the chance of a day at or below `threshold`."""
    values = np.asarray(returns, dtype=float)
    mean = values.mean()
    std = values.std(ddof=1)
    df, loc, scale = stats.t.fit(values)
    return {
        "mean": float(mean),
        "std": float(std),
        "skew": float(stats.skew(values)),
        "excess_kurtosis": float(stats.kurtosis(values)),
        "worst_day": float(values.min()),
        "observed_tail": float(np.mean(values <= threshold)),
        "normal_tail": float(stats.norm.cdf(threshold, loc=mean, scale=std)),
        "t_tail": float(stats.t.cdf(threshold, df, loc, scale)),
    }


def deposit_rate(tenors, rates, months):
    """Deposit rate for `months`, interpolated linearly between quotes; ValueError outside them."""
    if not min(tenors) <= months <= max(tenors):
        raise ValueError(f"{months} months is outside the quoted maturities {min(tenors)} to {max(tenors)}")
    return float(interp1d(tenors, rates)(months))


# Scratch area: Camille's three questions.
valuations = pd.read_csv("iyer_valuations.csv", parse_dates=["date"])
returns = daily_returns(valuations)
print(f"Time-weighted return: {time_weighted_return(valuations):.2%} a year (money-weighted: 5.77%)")
for key, value in return_profile(returns).items():
    print(f"{key:>16}: {value:.5f}")
print(f"Worst day: {returns.idxmin():%d %B %Y}")
print(f"7-month deposit rate: {deposit_rate([1, 3, 6, 12, 24], [0.0380, 0.0390, 0.0395, 0.0385, 0.0370], 7):.4%}")
