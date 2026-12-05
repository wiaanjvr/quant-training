from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import brentq


def base_returns(local_returns, currencies, fx_rates, curves, base, hedged=False):
    """Daily returns in the base currency, unhedged or hedged with a forward rolled daily."""
    usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    move = usd.div(usd[base], axis=0).pct_change().reindex(local_returns.index)
    three_month = curves[curves["tenor"] == "3M"].pivot(index="date", columns="currency", values="yield").reindex(local_returns.index)
    out = {}
    for holding in local_returns.columns:
        c, r = currencies[holding], local_returns[holding]
        if c == base:
            out[holding] = r
        elif hedged:
            out[holding] = r + (three_month[base] - three_month[c]) / 252
        else:
            out[holding] = (1 + r) * (1 + move[c]) - 1
    return pd.DataFrame(out, index=local_returns.index)


def _months_back(d, months):
    m = d.month - 1 - months
    return date(d.year + m // 12, m % 12 + 1, d.day)


def bond_risk(coupon, f, maturity, clean, settle):
    settle, maturity = date.fromisoformat(settle), date.fromisoformat(maturity)
    dates = [maturity]
    while _months_back(dates[-1], 12 // f) > settle:
        dates.append(_months_back(dates[-1], 12 // f))
    dates.reverse()
    w = (dates[0] - settle).days / (dates[0] - _months_back(dates[0], 12 // f)).days
    t = (w + np.arange(len(dates))) / f
    cash = np.full(len(dates), 100 * coupon / f)
    cash[-1] += 100
    dirty = clean + 100 * coupon / f * (1 - w)
    price = lambda y: float(np.sum(cash * (1 + y / f) ** (-f * t)))  # noqa: E731
    y = brentq(lambda v: price(v) - dirty, -0.5, 2.0, xtol=1e-14)
    pv = cash * (1 + y / f) ** (-f * t)
    return {"dirty": dirty, "ytm": y, "duration": float(np.sum(t * pv) / dirty / (1 + y / f)),
            "convexity": float(np.sum(t * (t + 1 / f) * pv) / dirty / (1 + y / f) ** 2), "maturity": float(t[-1]),
            "price": price}


positions = pd.read_csv("farrington_positions.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
bonds = pd.read_csv("bonds.csv").set_index("bond_id")
bond_returns = pd.read_csv("bond_returns.csv", parse_dates=["date"]).set_index("date")
pd_table = pd.read_csv("rating_pd.csv").set_index("rating")["pd_1y"]
usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
in_gbp = usd.div(usd["GBP"], axis=0).iloc[-1]
today = curves[curves["date"] == "2026-10-30"]

currencies = positions.set_index("holding")["currency"]
local, values, risk = {}, {}, {}
for p in positions.itertuples():
    if p.kind == "share":
        local[p.holding] = prices[p.holding].pct_change()
        values[p.holding] = p.quantity * prices[p.holding].iloc[-1] * in_gbp[p.currency]
    else:
        b = bonds.loc[p.holding]
        risk[p.holding] = bond_risk(b.coupon_rate, int(b.coupons_per_year), b.maturity_date, b.clean_price, "2026-10-30")
        local[p.holding] = bond_returns[p.holding]
        values[p.holding] = p.quantity * risk[p.holding]["dirty"] / 100 * in_gbp[p.currency]
local = pd.DataFrame(local).dropna()
values = pd.Series(values)
w = values / values.sum()

unhedged = base_returns(local, currencies, fx_rates, curves, "GBP") @ w
hedged = base_returns(local, currencies, fx_rates, curves, "GBP", hedged=True) @ w
move = usd.div(usd["GBP"], axis=0)[["USD", "ZAR"]].pct_change().reindex(local.index)
exposure = w.groupby(currencies).sum()[["USD", "ZAR"]]
joint = pd.concat([local, move.add_prefix("fx:")], axis=1)
x = pd.concat([w, exposure.add_prefix("fx:")])
cov = joint.cov() * 252
sigma = float(np.sqrt(x @ cov @ x))
parts = x * (cov @ x) / sigma
y3 = today[today["tenor"] == "3M"].set_index("currency")["yield"]

dv01 = loss = approx = expected = 0.0
for holding, r in risk.items():
    face = positions.set_index("holding").loc[holding, "quantity"]
    value = values[holding]
    dv01 += r["duration"] * value * 1e-4
    loss += (r["price"](r["ytm"] + 0.01) / r["dirty"] - 1) * value
    approx += (-r["duration"] * 0.01 + 0.5 * r["convexity"] * 0.01 ** 2) * value
    expected += pd_table[bonds.loc[holding, "rating"]] * (value - 0.40 * face * in_gbp["ZAR"])
long_bond = risk["VHB062"]
par = today[today["currency"] == "ZAR"].set_index("tenor")["yield"]
spread = long_bond["ytm"] - np.interp(long_bond["maturity"], [1, 2, 5, 10, 30], par[["1Y", "2Y", "5Y", "10Y", "30Y"]])

FINDINGS = {
    "value": float(values.sum()),
    "returns_used": len(local),
    "volatility_unhedged": float(unhedged.std() * np.sqrt(252)),
    "volatility_hedged": float(hedged.std() * np.sqrt(252)),
    "currency_share": float(parts.filter(like="fx:").sum() / sigma),
    "hedge_cost": float(sum(exposure[c] * (y3[c] - y3["GBP"]) for c in exposure.index)),
    "dv01": dv01,
    "loss_100bp": loss,
    "loss_100bp_approx": approx,
    "spread_2036": float(spread),
    "expected_loss": expected,
    "implied_pd_2036": float(spread / 0.6),
}
for key, value in FINDINGS.items():
    print(f"{key:20s} {value:,.5f}")

report = f"""# The Farrington family: currency, rate and credit risk

## Method
Today's sterling values set constant weights over the 586 dates on which every holding has a return. Foreign
returns are compounded with currency moves when unhedged, or combined with the same-date 3M interest
differential when hedged. Bond yield shocks are repriced from the remaining cash flows.

## Results
Annual volatility is {FINDINGS['volatility_unhedged']:.2%} unhedged and
{FINDINGS['volatility_hedged']:.2%} when both foreign currencies are fully hedged. The hedge cost is
{FINDINGS['hedge_cost']:.2%} of value. A 100 bp rise in rand yields costs GBP {-FINDINGS['loss_100bp']:,.0f}
when repriced; the two bonds' expected credit loss is GBP {FINDINGS['expected_loss']:,.0f}.

## Limitations
The window and its currency correlations are historical, the interest-rate differential can change, and
duration describes small parallel moves. Full repricing does not remove credit or recovery uncertainty, and
the rating table is an assumption rather than a forecast of default.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
