from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import brentq


def library_replay(values, currencies, prices, fx_rates, start, end, base):
    """P&L in the base currency of replaying a window on today's holdings; holdings without prices are held."""
    closes = prices.pivot(index="date", columns="ticker", values="close")
    closes.index = pd.to_datetime(closes.index)
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    in_base = usd.div(usd[base], axis=0)
    fx_move = in_base.loc[end] / in_base.loc[start] - 1
    moved = [h for h in values.index if h in closes.columns]
    m = closes.loc[end, moved] / closes.loc[start, moved] - 1
    x = currencies[moved].map(fx_move)
    return float((values[moved] * ((1 + m) * (1 + x) - 1)).sum())


def _back(d, months):
    k = d.month - 1 - months
    return date(d.year + k // 12, k % 12 + 1, d.day)


def bond(coupon, f, maturity, clean, settle="2026-10-30"):
    settle, maturity = date.fromisoformat(settle), date.fromisoformat(maturity)
    dates = [maturity]
    while _back(dates[-1], 12 // f) > settle:
        dates.append(_back(dates[-1], 12 // f))
    dates.reverse()
    w = (dates[0] - settle).days / (dates[0] - _back(dates[0], 12 // f)).days
    t = (w + np.arange(len(dates))) / f
    cash = np.full(len(dates), 100 * coupon / f)
    cash[-1] += 100
    price = lambda y: float(np.sum(cash * (1 + y / f) ** (-f * t)))  # noqa: E731
    dirty = clean + 100 * coupon / f * (1 - w)
    y = brentq(lambda v: price(v) - dirty, -0.5, 2.0, xtol=1e-14)
    pv = cash * (1 + y / f) ** (-f * t)
    return {"dirty": dirty, "ytm": y, "duration": float(np.sum(t * pv) / dirty / (1 + y / f)), "maturity": float(t[-1]),
            "change": lambda dy: price(y + dy) / dirty - 1}


def reverse_stress(s, cov, loss):
    q = float(s @ cov @ s)
    return -loss * (cov @ s) / q, loss / np.sqrt(q)


positions = pd.read_csv("iyer_positions.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
closes = prices.pivot(index="date", columns="ticker", values="close")
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
bonds = pd.read_csv("bonds.csv").set_index("bond_id")
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()

currencies = positions.set_index("holding")["currency"]
kinds = positions.set_index("holding")["kind"]
values, risk = {}, {}
for p in positions.itertuples():
    if p.kind == "share":
        values[p.holding] = p.quantity * closes[p.holding].iloc[-1] * usd[p.currency].iloc[-1]
    elif p.kind == "bond":
        b = bonds.loc[p.holding]
        risk[p.holding] = bond(b.coupon_rate, int(b.coupons_per_year), b.maturity_date, b.clean_price)
        risk[p.holding]["rating"] = b.rating
        values[p.holding] = p.quantity * risk[p.holding]["dirty"] / 100
    else:
        values[p.holding] = p.quantity * nav[p.holding].iloc[-1]
values = pd.Series(values)
total = values.sum()
shares = kinds[kinds == "share"].index
local = closes[shares].pct_change()
beta = pd.Series({h: pd.concat([local[h], index], axis=1).dropna().cov().iloc[0, 1] / index.dropna().var() for h in shares})


def env(name):
    return pd.read_parquet(f"{name}_prices.parquet")


bear = library_replay(values, currencies, env("bear"), fx_rates, "2023-11-08", "2026-02-10", "USD")
turn = library_replay(values, currencies, env("regime_change"), fx_rates, "2025-05-15", "2026-07-16", "USD")
shock_shares = library_replay(values, currencies, env("rate_shock"), fx_rates, "2024-08-21", "2025-01-08", "USD")
m = pd.read_csv("rate_shock_market.csv", parse_dates=["date"]).set_index("date")
d2 = m.loc["2025-01-08", "yield_usd_2y"] - m.loc["2024-08-21", "yield_usd_2y"]
d10 = m.loc["2025-01-08", "yield_usd_10y"] - m.loc["2024-08-21", "yield_usd_10y"]
shock_bonds = sum(values[h] * r["change"](float(np.interp(r["maturity"], [2, 10], [d2, d10]))) for h, r in risk.items())

dv01 = sum(r["duration"] * values[h] * 1e-4 for h, r in risk.items())
sterling = values[currencies == "GBP"].sum()
s = np.array([(values[shares] * beta).sum(), -dv01 * 1e4, sterling, values["KGLD"]])

spread_move = {"AAA": 0.0, "BBB": 0.025, "B": 0.06}
crash = (sum(values[h] * ((1 + beta[h] * -0.35) * (1 + (-0.15 if currencies[h] == "GBP" else 0.0)) - 1) for h in shares)
         + sum(values[h] * r["change"](-0.01 + spread_move[r["rating"]]) for h, r in risk.items()) + values["KGLD"] * 0.15)
crash_linear = (s[0] * -0.35 + s[2] * -0.15 + s[3] * 0.15
                - sum(r["duration"] * values[h] * (-0.01 + spread_move[r["rating"]]) for h, r in risk.items()))

ten = curves[(curves["currency"] == "USD") & (curves["tenor"] == "10Y")].set_index("date")["yield"]
gold = pd.read_csv("commodities.csv", parse_dates=["date"]).query("commodity == 'gold'").set_index("date")["price_usd"]
factors = pd.DataFrame({"equity": index, "rates": ten.diff(), "sterling": usd["GBP"].pct_change(),
                        "gold": gold.pct_change()}).dropna()
regime = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"].reindex(factors.index)
stressed = factors[regime.isin(["bear", "high_volatility"])]
x, k_quarter = reverse_stress(s, factors.cov().to_numpy() * 63, total / 3)

FINDINGS = {
    "value": float(total),
    "bear_pnl": bear / total,
    "turn_pnl": turn / total,
    "rate_shock_pnl": (shock_shares + shock_bonds) / total,
    "rate_shock_bonds": float(shock_bonds),
    "equity_per_pct": float(s[0] * 0.01),
    "dv01": float(dv01),
    "crash_pnl": float(crash / total),
    "crash_linear": float(crash_linear / total),
    "reverse_equity": float(x[0]),
    "k_quarter": float(k_quarter),
    "k_year": float(reverse_stress(s, factors.cov().to_numpy() * 252, total / 3)[1]),
    "k_quarter_stress": float(reverse_stress(s, stressed.cov().to_numpy() * 63, total / 3)[1]),
}
for key, value in FINDINGS.items():
    print(f"{key:18s} {value:,.4f}")

report = f"""# The Iyer Family Trust: historical and designed stress tests

## Method
The library windows are replayed on today's values, compounding each holding's local move with its currency.
Bonds are repriced through the remaining cash flows in the rate shock and hypothetical crash. The reverse stress
uses the four factors' common-date daily covariance scaled to the stated horizon.

## Results
The turn costs {FINDINGS['turn_pnl']:.1%} of today's value. The committee's crash costs
{FINDINGS['crash_pnl']:.1%} repriced in full, against {FINDINGS['crash_linear']:.1%} from linear sensitivities.
A loss of one third over 63 days is {FINDINGS['k_quarter']:.2f} standard deviations away, and
{FINDINGS['k_quarter_stress']:.2f} on stressed days' covariance.

## Limitations
A stress test is neither a forecast nor a probability of the event. The synthetic histories are incomplete,
bonds and gold are held in the historical replays, and the covariance and factor sensitivities can change.
Reverse stress identifies one linear combination, not a worst case.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
