# Explore: how much could the Chen-Whitfield Family lose? Historical against parametric VaR. Nothing here is graded.
import numpy as np
import pandas as pd
from scipy import stats

confidence = 0.99
horizon = 1                  # business days; 21 is the firm's month
start = "2023-11-02"         # first return in the window

prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
usd = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
usd["USD"] = 1.0
holdings = pd.read_csv("holdings.csv").merge(pd.read_csv("accounts.csv"), on="account_id")
positions = holdings[holdings["client_id"] == "C022"].groupby(["ticker", "currency"])["quantity"].sum()

# each holding's value in USD (the base currency) on every date, then today's weights held constant
in_usd = pd.DataFrame({t: prices[t] * usd[c] for t, c in positions.index})
value_today = in_usd.iloc[-1] * positions.droplevel("currency")
weights = value_today / value_today.sum()
returns = in_usd.pct_change().iloc[1:].loc[start:]
portfolio = returns @ weights

alpha = 1 - confidence
if horizon == 1:
    window = portfolio
else:
    window = (1 + portfolio).rolling(horizon).apply(np.prod, raw=True).dropna() - 1   # overlapping h-day returns
historical = -np.quantile(window, alpha)
parametric = stats.norm.ppf(confidence) * portfolio.std() * np.sqrt(horizon)      # zero mean
total = value_today.sum()
print(f"Chen-Whitfield, USD {total:,.0f}; {len(portfolio)} daily returns from {portfolio.index[0].date()}")
print(f"{horizon}-day {confidence:.0%} VaR  historical {historical:.2%} (USD {historical * total:,.0f})"
      f"  parametric {parametric:.2%} (USD {parametric * total:,.0f})")
if horizon > 1:
    print(f"  square-root-of-time on the 1-day historical: {-np.quantile(portfolio, alpha) * np.sqrt(horizon):.2%}")
