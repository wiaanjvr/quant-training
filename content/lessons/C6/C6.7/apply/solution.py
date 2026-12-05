import math

import numpy as np
import pandas as pd
from scipy import stats


def holding_liquidity(positions, market, as_of, participation=0.2):
    """Value, ADV, spread, days to liquidate and cost of an orderly sale, per holding, as of a date."""
    known = market[market["date"] <= pd.Timestamp(as_of)]
    close = known.pivot(index="date", columns="ticker", values="close")
    volume = known.pivot(index="date", columns="ticker", values="volume")
    spread = known.pivot(index="date", columns="ticker", values="spread_bps")
    daily_vol = close.pct_change().iloc[1:].std()
    rows = {}
    for p in positions.itertuples():
        if p.kind == "private":
            rows[p.holding] = {"value": p.last_value, "adv": np.nan, "spread_bps": np.nan, "days": np.nan, "cost": 0.0}
            continue
        value = p.quantity * close[p.holding].iloc[-1]
        if p.kind == "fund":
            rows[p.holding] = {"value": value, "adv": np.nan, "spread_bps": np.nan, "days": 1, "cost": 0.0}
            continue
        adv, s = volume[p.holding].iloc[-20:].mean(), spread[p.holding].iloc[-20:].mean()
        days = math.ceil(p.quantity / (participation * adv))
        cost = value * (0.5 * s / 1e4 + daily_vol[p.holding] * math.sqrt(p.quantity / (days * adv)))
        rows[p.holding] = {"value": value, "adv": adv, "spread_bps": s, "days": days, "cost": cost}
    return pd.DataFrame.from_dict(rows, orient="index")


def liquidation_var(values, days, cov, confidence):
    V, d = values.to_numpy(dtype=float), days.to_numpy(dtype=float)
    S = cov.loc[values.index, values.index].to_numpy(dtype=float)
    total = sum((V * np.maximum(0.0, (d - k + 1) / d)) @ S @ (V * np.maximum(0.0, (d - k + 1) / d))
                for k in range(1, int(d.max()) + 1))
    return float(stats.norm.ppf(confidence) * math.sqrt(total))


positions = pd.read_csv("beaumont_positions.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
spreads = pd.read_csv("spreads.csv", parse_dates=["date"])
navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).rename(columns={"fund_id": "ticker", "nav": "close"})
market = pd.concat([prices.merge(spreads, on=["date", "ticker"]), navs[["date", "ticker", "close"]]], ignore_index=True)

table = holding_liquidity(positions, market, "2026-10-30")
w = table["value"] / table["value"].sum()
liquid = table[table["days"].notna()]
closes = market.pivot(index="date", columns="ticker", values="close")[liquid.index]
cov = closes.pct_change().iloc[1:].cov()
V = liquid["value"]
var = float(stats.norm.ppf(0.99) * np.sqrt(V @ cov @ V))
lvar = liquidation_var(V, liquid["days"], cov, 0.99) + float(table["cost"].sum())

shares_m = pd.read_csv("fundamentals.csv").query("fiscal_year == 2025").set_index("ticker")["shares_m"]
currency = pd.read_csv("securities.csv").set_index("ticker")["currency"]
usd = pd.read_csv("fx_rates.csv", parse_dates=["date"]).query("date == '2026-10-30'").set_index("currency")["usd_per_unit"]
caps = shares_m * prices[prices["date"] == "2026-10-30"].set_index("ticker")["close"] * currency.map(usd).fillna(1.0)

crisis = pd.read_parquet("liquidity_crisis_prices.parquet")
bmh = crisis[(crisis["ticker"] == "BMH") & (crisis["date"] <= "2025-01-29")]
qty = positions.set_index("holding")["quantity"]

FINDINGS = {
    "value": float(table["value"].sum()),
    "hhi": float((w ** 2).sum()),
    "effective_number": float(1 / (w ** 2).sum()),
    "top_share": float(w.max()),
    "look_through_bmh": float(w["BMH"] + w["MWEI"] * caps["BMH"] / caps.sum()),
    "bmh_days": int(table.loc["BMH", "days"]),
    "week_share": float((liquid["value"] * np.minimum(1.0, 5 / liquid["days"])).sum() / table["value"].sum()),
    "var": var,
    "lvar": lvar,
    "sale_cost": float(table["cost"].sum()),
    "bmh_risk_share": float(V["BMH"] * (cov @ V)["BMH"] / (V @ cov @ V)),
    "crisis_bmh_days": math.ceil(qty["BMH"] / (0.2 * bmh["volume"].iloc[-20:].mean())),
}
print(table.round(2).to_string())
for key, value in FINDINGS.items():
    print(f"{key:18s} {value:,.4f}")

report = f"""# The Beaumont family: liquidity and concentration

## Method
Each holding is valued on 30 October 2026 in US dollars. Shares sell at no more than 20% of their 20-day
average volume, ETFs and ETCs take one day, and the private fund is not liquidatable. The daily return
covariance is combined with each holding's remaining exposure through its orderly sale, then selling costs are added.

## Results
The family's 1-day 99% VaR is USD {FINDINGS['var']:,.0f}; its liquidity-adjusted VaR is USD
{FINDINGS['lvar']:,.0f}, including USD {FINDINGS['sale_cost']:,.0f} of sale costs. Beaumont Hotels takes
{FINDINGS['bmh_days']} days to sell, against {FINDINGS['crisis_bmh_days']} in the liquidity-crisis history.

## Limitations
The model assumes independent normal days, today's volatilities, volumes and spreads, and a fixed selling pace.
Volumes can fall and spreads can widen together in a crisis; the private fund's smoothed NAV cannot reveal its
true market or liquidity risk. The figures are measures of exposure, not forecasts of a sale.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
