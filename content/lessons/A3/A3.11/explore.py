# Explore: change values, run, read the output. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy import stats
from scipy.interpolate import interp1d
from scipy.optimize import brentq

# 1. The Iyer Family Trust's year, from the family's point of view (pounds):
#    the opening value counts as paid in (negative), withdrawals as taken out (positive),
#    September's deposit as paid in (negative), and the closing value as taken out (positive).
dates = pd.to_datetime([
    "2025-12-31", "2026-01-12", "2026-02-11", "2026-03-11", "2026-04-10", "2026-05-12", "2026-06-10",
    "2026-07-10", "2026-08-12", "2026-09-04", "2026-09-10", "2026-10-12", "2026-10-30",
])
amounts = np.array([
    -1_662_995.89, 5_100, 5_100, 5_100, 5_100, 5_100, 5_100,
    5_100, 5_100, -220_000, 5_100, 5_100, 2_263_627.94,
])
times = (dates - dates[0]).days.to_numpy() / 365     # years since the first date


def npv(rate):
    """Net present value of the Iyers' flows at an annual rate."""
    return np.sum(amounts / (1 + rate) ** times)


low, high = -0.99, 10.0
print("NPV at the ends of the bracket:", round(npv(low)), round(npv(high)))
rate = brentq(npv, low, high)
print(f"Money-weighted return: {rate:.2%} a year, {(1 + rate) ** (times[-1]) - 1:.2%} over the period")

# 2. Daily returns of one share.
prices = pd.read_csv("prices.csv", parse_dates=["date"])
ticker = "NGB"
close = prices[prices["ticker"] == ticker].set_index("date")["close"]
returns = close.pct_change().dropna()
print(ticker, stats.describe(returns))

# 3. The firm's sterling deposit rates, quoted at five maturities in months.
tenors = [1, 3, 6, 12, 24]
quoted = [0.0380, 0.0390, 0.0395, 0.0385, 0.0370]
curve = interp1d(tenors, quoted)
print("7-month rate:", round(float(curve(7)), 5))
