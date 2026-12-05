import math

import numpy as np
import pandas as pd
from scipy import stats


def liquidity_risk(positions, market, as_of, confidence):
    """Concentration, days to liquidate, liquidity profile, 1-day and liquidity-adjusted VaR, as of a date."""
    known = market[market["date"] <= pd.Timestamp(as_of)]
    close = known.pivot(index="date", columns="ticker", values="close")
    volume = known.pivot(index="date", columns="ticker", values="volume")
    spread = known.pivot(index="date", columns="ticker", values="spread_bps")
    returns = close.pct_change().iloc[1:]
    values, days, cost = {}, {}, {}
    for p in positions.itertuples():
        if p.kind == "private":
            values[p.holding], days[p.holding], cost[p.holding] = p.last_value, np.nan, 0.0
            continue
        values[p.holding] = p.quantity * close[p.holding].iloc[-1]
        if p.kind == "fund":
            days[p.holding], cost[p.holding] = 1, 0.0
            continue
        adv = volume[p.holding].iloc[-20:].mean()
        days[p.holding] = math.ceil(p.quantity / (0.2 * adv))
        cost[p.holding] = values[p.holding] * (0.5 * spread[p.holding].iloc[-20:].mean() / 1e4
                                               + returns[p.holding].std() * math.sqrt(p.quantity / (days[p.holding] * adv)))
    values, days, cost = pd.Series(values, dtype=float), pd.Series(days, dtype=float), pd.Series(cost, dtype=float)
    w = values / values.sum()
    sellable = days.dropna().index
    V, d = values[sellable].to_numpy(), days[sellable].to_numpy()
    S = returns[sellable].cov().to_numpy()
    z = stats.norm.ppf(confidence)
    exit_variance = sum((V * np.maximum(0.0, (d - k + 1) / d)) @ S @ (V * np.maximum(0.0, (d - k + 1) / d))
                        for k in range(1, int(d.max()) + 1))
    return {
        "value": float(values.sum()),
        "hhi": float((w ** 2).sum()),
        "effective_number": float(1 / (w ** 2).sum()),
        "top_share": float(w.max()),
        "days": days,
        "profile": pd.Series({D: float((V * np.minimum(1.0, D / d)).sum() / values.sum()) for D in (1, 5, 21, 63)}),
        "var": float(z * math.sqrt(V @ S @ V)),
        "lvar": float(z * math.sqrt(exit_variance) + cost.sum()),
        "cost": float(cost.sum()),
        "not_liquidatable": float(values.drop(sellable).sum()),
    }


positions = pd.read_csv("beaumont_positions.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
spreads = pd.read_csv("spreads.csv", parse_dates=["date"])
navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).rename(columns={"fund_id": "ticker", "nav": "close"})
market = pd.concat([prices.merge(spreads, on=["date", "ticker"]), navs[["date", "ticker", "close"]]], ignore_index=True)

before = liquidity_risk(positions, market, "2026-10-30", 0.99)
last = market[market["date"] == "2026-10-30"].set_index("ticker")["close"]
after_positions = positions.copy()
after_positions["quantity"] = after_positions["quantity"].astype(float)
after_positions.loc[after_positions["holding"] == "BMH", "quantity"] -= 2_000_000
after_positions.loc[after_positions["holding"] == "MWEI", "quantity"] += 2_000_000 * last["BMH"] / last["MWEI"]
after = liquidity_risk(after_positions, market, "2026-10-30", 0.99)

FINDINGS = {
    "hhi_after": after["hhi"],
    "bmh_days_after": int(after["days"]["BMH"]),
    "var_after": after["var"],
    "lvar_after": after["lvar"],
    "var_cut": (before["var"] - after["var"]) / before["var"],
    "lvar_cut": (before["lvar"] - after["lvar"]) / before["lvar"],
}
report = f"""# The Beaumont family: a first sale of Beaumont Hotels

## Method
Holdings valued in US dollars on 30 October 2026. Days to liquidate follow the desk's rules: at most 20% of the
20-day average volume a day, ETFs in a day, the private fund never before its term. The liquidity-adjusted VaR (99%,
normal) adds up the market risk of every day of an orderly sale in equal slices, plus the spread and impact costs.

## Results
Before the sale: HHI {before['hhi']:.3f}, 1-day VaR USD {before['var']:,.0f}, liquidity-adjusted VaR
USD {before['lvar']:,.0f}, Beaumont Hotels {int(before['days']['BMH'])} days. After selling 2,000,000 shares into MWEI:
HHI {after['hhi']:.3f}, 1-day VaR USD {after['var']:,.0f} ({FINDINGS['var_cut']:.0%} lower), liquidity-adjusted VaR
USD {after['lvar']:,.0f} ({FINDINGS['lvar_cut']:.0%} lower), Beaumont Hotels {FINDINGS['bmh_days_after']} days.

## Limitations
The figures assume a normal market with independent days over months, today's volumes and spreads, and a fixed pace of
sale; in the firm's liquidity-crisis history the same stake took almost twice as long to sell. VaR is not a maximum
loss. The private fund (USD {before['not_liquidatable']:,.0f}) cannot be sold and its smoothed NAV understates its risk.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
print(FINDINGS)
