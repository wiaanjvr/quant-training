# Explore: the Okafor Family Trust's risk, measured several ways. Nothing here is graded.
import numpy as np
import pandas as pd

window_start = "2023-11-01"       # first return date to use
frequency = "daily"               # "daily", "weekly" or "monthly"

weights = pd.read_csv("okafor_weights.csv").set_index("ticker")["weight"]
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
currency = pd.read_csv("securities.csv").set_index("ticker")["currency"]
regimes = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]

usd = pd.DataFrame({t: prices[t] * fx[currency[t]] for t in weights.index})      # closes in dollars
if frequency == "weekly":
    usd = usd.resample("W-FRI").last()
elif frequency == "monthly":
    usd = usd.groupby([usd.index.year, usd.index.month]).tail(1)
per_year = {"daily": 252, "weekly": 52, "monthly": 12}[frequency]
returns = usd.pct_change().iloc[1:].loc[window_start:]

cov = returns.cov() * per_year
w = weights.reindex(cov.index)
vol = float(np.sqrt(w @ cov @ w))
print(f"{frequency} returns from {returns.index[0].date()}: {len(returns)} of them, portfolio volatility {vol:.4f}")

daily = (pd.DataFrame({t: prices[t] * fx[currency[t]] for t in weights.index})).pct_change().iloc[1:]
for regime in ["calm", "bull", "bear", "high_volatility"]:
    part = daily[regimes.reindex(daily.index) == regime]
    c = part.corr().to_numpy()
    average = (c.sum() - len(c)) / (len(c) * (len(c) - 1))
    print(f"{regime:16s} {len(part):4d} days  volatility {float(np.sqrt(w @ (part.cov() * 252) @ w)):.4f}  average correlation {average:.2f}")
