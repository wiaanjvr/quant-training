# Explore: the Ferrand Growth Fund's five calendar years and the Rothwell family's money. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy.optimize import brentq

returns = [0.28, -0.16, 0.24, -0.05, 0.19]          # calendar years 2021 to 2025, net of the fund's charges
purchases = {"2020-12-31": 1_000_000, "2021-12-31": 750_000, "2023-12-29": 750_000}   # GBP, at the year-end NAV

r = np.array(returns)
arithmetic = r.mean()
geometric = np.prod(1 + r) ** (1 / len(r)) - 1

year_ends = pd.to_datetime(["2020-12-31", "2021-12-31", "2022-12-30", "2023-12-29", "2024-12-31", "2025-12-31"])
nav = pd.Series(100 * np.cumprod(np.r_[1.0, 1 + r]), index=year_ends)       # NAV per unit at each year end

# The family's money: units bought at each NAV, everything valued at the last NAV (A3.11's MWR, ACT/365)
flows = pd.Series(purchases, dtype=float)
flows.index = pd.to_datetime(flows.index)
units = (flows / nav[flows.index]).sum()
final_value = units * nav.iloc[-1]
dates = pd.DatetimeIndex(list(flows.index) + [nav.index[-1]])
years = (dates - nav.index[0]).days.to_numpy() / 365
cash = np.r_[-flows.to_numpy(), final_value]            # paid in is negative, the final value positive
client_mwr = brentq(lambda m: np.sum(cash / (1 + m) ** years), -0.99, 10.0)

print(f"arithmetic mean {arithmetic:.4f}   geometric mean {geometric:.4f}   drag {arithmetic - geometric:.4f}")
print(f"paid in GBP {flows.sum():,.0f}, worth GBP {final_value:,.0f}; money-weighted return {client_mwr:.4f}")
