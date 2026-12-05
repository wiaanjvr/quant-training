import math

import numpy as np
import pandas as pd
from scipy import stats


def concentration(values, n=3, groups=None):
    """Herfindahl index, effective number and top-n share of the weights (of groups, if given)."""
    w = values / values.sum()
    if groups is not None:
        w = w.groupby(groups.reindex(w.index)).sum()
    hhi = float((w ** 2).sum())
    return {"hhi": hhi, "effective_number": 1 / hhi, "top_share": float(w.nlargest(n).sum())}


def days_to_liquidate(quantity, volumes, participation=0.2):
    """Whole business days to sell at no more than `participation` of the 20-day average volume."""
    adv = volumes.iloc[-20:].mean()
    return int(math.ceil(quantity / (participation * adv)))


def sale_cost(value, quantity, days, adv, spread_bps, daily_vol):
    """Half the spread plus the square-root impact of each day's slice (C1.3), in money."""
    return value * (0.5 * spread_bps / 1e4 + daily_vol * math.sqrt(quantity / (days * adv)))


def liquidation_var(values, days, cov, confidence):
    """Normal, zero-mean VaR of the market risk carried while every holding is sold in equal daily slices."""
    names = list(values.index)
    V = values.to_numpy(dtype=float)
    d = days.reindex(names).to_numpy(dtype=float)
    S = cov.loc[names, names].to_numpy(dtype=float)
    variance = 0.0
    for k in range(1, int(d.max()) + 1):
        x = V * np.maximum(0.0, (d - k + 1) / d)
        variance += x @ S @ x
    return float(stats.norm.ppf(confidence) * math.sqrt(variance))


def liquidity_profile(values, days, horizons):
    """Share of the total value sold within each horizon; holdings with no days are never sold."""
    d = days.reindex(values.index)
    sellable = d.notna()
    return pd.Series({D: float((values[sellable] * np.minimum(1.0, D / d[sellable])).sum() / values.sum())
                      for D in horizons})


holdings = pd.read_csv("holdings.csv").merge(pd.read_csv("accounts.csv"), on="account_id")
quantity = holdings[holdings["client_id"] == "C034"].groupby("ticker")["quantity"].sum()
prices = pd.read_csv("prices.csv", parse_dates=["date"])
closes = prices.pivot(index="date", columns="ticker", values="close")[quantity.index]
volumes = prices.pivot(index="date", columns="ticker", values="volume")[quantity.index]
spreads = pd.read_csv("spreads.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="spread_bps")
sectors = pd.read_csv("securities.csv").set_index("ticker")["sector"]

values = closes.iloc[-1] * quantity
returns = closes.pct_change().iloc[1:]
days = pd.Series({t: days_to_liquidate(quantity[t], volumes[t]) for t in quantity.index})
costs = pd.Series({t: sale_cost(values[t], quantity[t], days[t], volumes[t].iloc[-20:].mean(),
                                spreads[t].iloc[-20:].mean(), returns[t].std()) for t in quantity.index})
print("by holding", concentration(values), "by sector", concentration(values, groups=sectors))
print("days", days.to_dict(), "cost ZAR", round(costs.sum()))
print("1-day 99%", round(liquidation_var(values, days * 0 + 1, returns.cov(), 0.99)),
      "liquidation 99%", round(liquidation_var(values, days, returns.cov(), 0.99)))
print(liquidity_profile(values, days, [1, 5, 10, 21]).round(4).to_dict())
