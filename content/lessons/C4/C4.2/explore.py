# Explore: the balanced model over the last year, for a euro client. Nothing here is graded.
import numpy as np
import pandas as pd

base = "EUR"                 # the client's currency: EUR, GBP, ZAR or USD
rebalance = "monthly"        # "monthly" (the firm's rule), "daily" or "never"
targets = pd.Series({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10})

nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
price_of_dollar = 1 / fx[base]                               # base currency paid for one US dollar
returns = (1 + nav[targets.index].pct_change()).mul(price_of_dollar / price_of_dollar.shift(1), axis=0) - 1
returns = returns.loc["2025-10-31":"2026-10-30"]             # the last year

dates = returns.index
month_end = set(pd.Series(dates, index=dates).groupby([dates.year, dates.month]).max())
reset = {"monthly": month_end, "daily": set(dates), "never": set()}[rebalance]

w = targets.to_numpy(dtype=float)
weights, daily = [], []
for date, r in zip(dates, returns.to_numpy()):
    weights.append(w)
    daily.append(w @ r)
    w = w * (1 + r) / (1 + w @ r)
    if date in reset:
        w = targets.to_numpy(dtype=float)
weights = pd.DataFrame(weights, index=dates, columns=targets.index)
portfolio = pd.Series(daily, index=dates)
growth_before = (1 + portfolio).cumprod().shift(1, fill_value=1.0)       # value each morning, start = 1
contributions = (weights * returns).mul(growth_before, axis=0).sum()

print(f"{base}, rebalanced {rebalance}: return {(1 + portfolio).prod() - 1:.4f}")
print("contributions:", contributions.round(4).to_dict(), " sum", round(contributions.sum(), 4))
