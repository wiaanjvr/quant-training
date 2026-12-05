from datetime import date

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import brentq


def currency_risk(values, local_returns, currencies, fx_rates, curves, base, hedge):
    """Volatility with the given hedge ratios, the currencies' share of risk, the hedges' cost and a 1-month 95% VaR."""
    local = local_returns[values.index].dropna()
    w = values / values.sum()
    usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    move = usd.div(usd[base], axis=0).pct_change().reindex(local.index)
    y3 = curves[curves["tenor"] == "3M"].pivot(index="date", columns="currency", values="yield").reindex(local.index)
    foreign = sorted(set(currencies[values.index]) - {base})
    ratio = {c: float(hedge.get(c, 0.0)) for c in foreign}
    returns = {}
    for h in local.columns:
        c, r = currencies[h], local[h]
        if c == base:
            returns[h] = r
        else:
            unhedged = (1 + r) * (1 + move[c]) - 1
            returns[h] = ratio[c] * (r + (y3[base] - y3[c]) / 252) + (1 - ratio[c]) * unhedged
    portfolio = pd.DataFrame(returns) @ w
    exposure = pd.Series({c: w[currencies[w.index] == c].sum() * (1 - ratio[c]) for c in foreign}, dtype=float)
    joint = pd.concat([local, move[foreign].add_prefix("fx:")], axis=1)
    x = pd.concat([w, exposure.add_prefix("fx:")])
    cov = joint.cov() * 252
    sigma = float(np.sqrt(x @ cov @ x))
    share = float((x * (cov @ x)).filter(like="fx:").sum() / sigma ** 2)
    last = y3.iloc[-1]
    cost = sum(w[currencies[w.index] == c].sum() * ratio[c] * (last[c] - last[base]) for c in foreign)
    daily = float(portfolio.std())
    return {"volatility": daily * np.sqrt(252), "currency_share": share, "hedge_cost": float(cost),
            "var_month": float(stats.norm.ppf(0.95) * daily * np.sqrt(21))}


def _months_back(d, months):
    m = d.month - 1 - months
    return date(d.year + m // 12, m % 12 + 1, d.day)


def _bond(coupon, f, maturity, clean, settle):
    settle, maturity = date.fromisoformat(str(settle)[:10]), date.fromisoformat(str(maturity)[:10])
    dates = [maturity]
    while _months_back(dates[-1], 12 // f) > settle:
        dates.append(_months_back(dates[-1], 12 // f))
    dates.reverse()
    w = (dates[0] - settle).days / (dates[0] - _months_back(dates[0], 12 // f)).days
    t = (w + np.arange(len(dates))) / f
    cash = np.full(len(dates), 100 * coupon / f)
    cash[-1] += 100
    price = lambda y: float(np.sum(cash * (1 + y / f) ** (-f * t)))  # noqa: E731
    dirty = clean + 100 * coupon / f * (1 - w)
    return price, dirty, brentq(lambda v: price(v) - dirty, -0.5, 2.0, xtol=1e-14)


def bond_shock(coupon, frequency, maturity, clean, settle, shift):
    """Proportional change in the dirty price when the bond's own yield moves by `shift`, repriced in full."""
    price, dirty, y = _bond(coupon, frequency, maturity, clean, settle)
    return price(y + shift) / dirty - 1


positions = pd.read_csv("farrington_positions.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
bonds = pd.read_csv("bonds.csv").set_index("bond_id")
bond_returns = pd.read_csv("bond_returns.csv", parse_dates=["date"]).set_index("date")
usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
in_gbp = usd.div(usd["GBP"], axis=0).iloc[-1]

currencies = positions.set_index("holding")["currency"]
local, values = {}, {}
for p in positions.itertuples():
    if p.kind == "share":
        local[p.holding] = prices[p.holding].pct_change()
        values[p.holding] = p.quantity * prices[p.holding].iloc[-1] * in_gbp[p.currency]
    else:
        b = bonds.loc[p.holding]
        _, dirty, _ = _bond(b.coupon_rate, int(b.coupons_per_year), b.maturity_date, b.clean_price, "2026-10-30")
        local[p.holding] = bond_returns[p.holding]
        values[p.holding] = p.quantity * dirty / 100 * in_gbp[p.currency]
local, values = pd.DataFrame(local), pd.Series(values)

choices = {"none": {}, "rand": {"ZAR": 1.0}, "dollar": {"USD": 1.0}, "both": {"ZAR": 1.0, "USD": 1.0}}
results = {name: currency_risk(values, local, currencies, fx_rates, curves, "GBP", h) for name, h in choices.items()}
selloff_unhedged = selloff_hedged = 0.0
for holding in ("VHB061", "VHB062"):
    b = bonds.loc[holding]
    change = bond_shock(b.coupon_rate, int(b.coupons_per_year), b.maturity_date, b.clean_price, "2026-10-30", 0.05)
    selloff_unhedged += values[holding] * ((1 + change) * (1 - 0.15) - 1)
    selloff_hedged += values[holding] * change

FINDINGS = {
    "vol_unhedged": results["none"]["volatility"],
    "vol_hedge_rand": results["rand"]["volatility"],
    "vol_hedge_dollar": results["dollar"]["volatility"],
    "vol_hedge_both": results["both"]["volatility"],
    "best_hedge": min(results, key=lambda name: results[name]["volatility"]),
    "rand_hedge_cost": results["rand"]["hedge_cost"],
    "selloff_unhedged": selloff_unhedged,
    "selloff_hedged": selloff_hedged,
}
report = f"""# The Farrington family: hedge the rand?

## Method
Today's sterling weights held over the {len(local.dropna())} days on which every holding has a return. Hedged holdings earn
their local return plus the sterling-minus-foreign 3M yield difference; unhedged ones compound their local return with
the currency's move. Bonds are repriced in full at their own yield plus the scenario's rate and spread moves.

## Results
Volatility is {FINDINGS['vol_unhedged']:.2%} unhedged, {FINDINGS['vol_hedge_rand']:.2%} with the rand hedged,
{FINDINGS['vol_hedge_dollar']:.2%} with the dollar hedged and {FINDINGS['vol_hedge_both']:.2%} with both. Hedging the rand
costs {FINDINGS['rand_hedge_cost']:.2%} of the family's wealth a year at today's yields. In a rand sell-off (rand -15%,
rand yields +200 bps, Strand Residential's spread +300 bps) the two bonds would lose GBP {-selloff_unhedged:,.0f}
unhedged and GBP {-selloff_hedged:,.0f} hedged.

## Limitations
The window is little more than two years, set by the 2036 bond's issue; correlations between the pound, the dollar and
the rand change, and the dollar's cushion in sell-offs may not repeat. The hedge cost moves with interest rates, the
sell-off is a scenario rather than a forecast, and the bonds' credit risk remains whatever the currency does.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
print(FINDINGS)
