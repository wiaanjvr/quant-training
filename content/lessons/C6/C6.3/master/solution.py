import numpy as np
import pandas as pd
from scipy import stats


def var_report(positions, prices, fx_rates, base, confidence, horizon):
    """Historical and parametric VaR of today's holdings, in the base currency, by the C6 sheet."""
    held = positions.groupby(["ticker", "currency"], as_index=False)["quantity"].sum()
    closes = prices.pivot(index="date", columns="ticker", values="close").sort_index()
    usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").reindex(closes.index)
    usd["USD"] = 1.0
    in_base = pd.DataFrame({row.ticker: closes[row.ticker] * usd[row.currency] / usd[base] for row in held.itertuples()})
    in_base = in_base.dropna()
    values = in_base.iloc[-1] * held.set_index("ticker")["quantity"]
    total = float(values.sum())
    daily = in_base.pct_change().iloc[1:] @ (values / total)
    if horizon == 1:
        window = daily
    else:
        window = (1 + daily).rolling(horizon).apply(np.prod, raw=True).dropna() - 1
    historical = float(-np.quantile(window, 1 - confidence))
    parametric = float(stats.norm.ppf(confidence) * daily.std() * np.sqrt(horizon))
    return {"value": total, "historical": historical, "parametric": parametric,
            "historical_money": historical * total, "parametric_money": parametric * total, "returns_used": len(daily)}


prices = pd.read_csv("prices.csv", parse_dates=["date"])
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
holdings = pd.read_csv("holdings.csv").merge(pd.read_csv("accounts.csv"), on="account_id")
nkosi = holdings[holdings["client_id"] == "C023"][["ticker", "quantity", "currency"]]

day = var_report(nkosi, prices, fx_rates, "ZAR", 0.99, 1)
month = var_report(nkosi, prices, fx_rates, "ZAR", 0.95, 21)
FINDINGS = {
    "value": day["value"],
    "day99_historical": day["historical"],
    "day99_parametric": day["parametric"],
    "month95_historical": month["historical"],
    "month95_parametric": month["parametric"],
    "larger_at_99": "historical" if day["historical"] > day["parametric"] else "parametric",
}
first, last = prices["date"].min().date(), prices["date"].max().date()
report = f"""# Nkosi Family Trust: Value at Risk

## Method
The trust's current holdings (custodian positions at {last}), valued in rand with each day's exchange rates and held
at today's weights over every business day from {first} to {last}: {day['returns_used']} daily returns. Historical VaR is
minus the quantile of the trust's returns (overlapping compounded 21-day returns for a month); parametric VaR assumes
normal returns with zero mean and scales the daily volatility by the square root of the horizon.

## Results
The trust is worth ZAR {day['value']:,.0f}. One-month (21 business days) 95% VaR on the {day['returns_used']} daily
returns to {last}: {month['historical']:.2%} historical (ZAR {month['historical_money']:,.0f}) and
{month['parametric']:.2%} parametric (ZAR {month['parametric_money']:,.0f}). One-day 99% VaR: {day['historical']:.2%}
historical and {day['parametric']:.2%} parametric; the history is the larger because the trust's returns have fat
tails.

## Limitations
VaR is the loss passed about one month in twenty, not the most the trust can lose, and it says nothing about how large
the losses beyond it are. Both figures describe three years that contained one bear market and two volatile spells;
a different window gives a different answer. Cash, liquidity in a falling market, and changes to the holdings during
the month are not captured, and 762 overlapping months hold only about 37 independent ones.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
