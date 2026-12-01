import math

import numpy as np
import pandas as pd
from scipy import stats


def t_interval(x, level):
    """Two-sided t interval (low, high) for the mean of x."""
    n = len(x)
    half = stats.t.ppf(1 - (1 - level) / 2, n - 1) * x.std(ddof=1) / np.sqrt(n)
    return x.mean() - half, x.mean() + half


def interval_from_values(fund_values, index_values, frequency, level=0.95):
    """Interval for the annualised mean active return, from daily values, at a daily or monthly frequency."""
    if frequency == "daily":
        fund, index, periods = fund_values.pct_change(), index_values.pct_change(), 252
    else:
        fund = fund_values.resample("ME").last().pct_change()
        index = index_values.resample("ME").last().pct_change()
        periods = 12
    active = (fund - index).dropna().to_numpy()
    low, high = t_interval(active, level)
    return float(low * periods), float(high * periods)


def years_to_exclude_zero(annual_mean, tracking_error, level=0.95, periods_per_year=12):
    """Smallest whole number of years for which a record at exactly these figures has an interval above zero."""
    if annual_mean <= 0:
        return math.inf
    mean = annual_mean / periods_per_year
    sd = tracking_error / math.sqrt(periods_per_year)
    years = 1
    while True:
        n = years * periods_per_year
        if mean - stats.t.ppf(1 - (1 - level) / 2, n - 1) * sd / math.sqrt(n) > 0:
            return years
        years += 1


prices = pd.read_csv("fund_prices.csv", parse_dates=["date"])
haef = prices[prices["fund_id"] == "HAEF"].set_index("date")["nav"]
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
for frequency in ("daily", "monthly"):
    low, high = interval_from_values(haef, index, frequency)
    print(f"HAEF, {frequency}: ({low:.4f}, {high:.4f})")
print("Thursley's pitch would need", years_to_exclude_zero(0.02, 0.06), "years")
