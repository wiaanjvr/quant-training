from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import brentq


def worst_window(values, currencies, prices, fx_rates, base, days):
    """The window of `days` dates whose replay on today's holdings loses the most."""
    closes = prices.pivot(index="date", columns="ticker", values="close")
    closes.index = pd.to_datetime(closes.index)
    usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    in_base = usd.div(usd[base], axis=0).reindex(closes.index)
    moved = [h for h in values.index if h in closes.columns]
    P = closes[moved].to_numpy(dtype=float)
    X = in_base[currencies[moved]].to_numpy(dtype=float)
    growth = (P[days:] / P[:-days]) * (X[days:] / X[:-days]) - 1
    pnl = growth @ values[moved].to_numpy(dtype=float)
    i = int(np.argmin(pnl))
    return {"start": closes.index[i], "end": closes.index[i + days], "pnl": float(pnl[i])}


def crisis_reverse_stress(sensitivities, vols, correlation, loss):
    """Repair a hand-set correlation matrix if it is not valid, then the most likely moves that lose `loss`."""
    C = correlation.to_numpy(dtype=float)
    repaired = bool(np.linalg.eigvalsh(C).min() < 0)
    if repaired:
        values, vectors = np.linalg.eigh(C)
        B = vectors @ np.diag(np.maximum(values, 1e-6)) @ vectors.T
        C = B / np.sqrt(np.outer(np.diag(B), np.diag(B)))
    sd = vols.reindex(correlation.index).to_numpy(dtype=float)
    S = C * np.outer(sd, sd)
    s = sensitivities.reindex(correlation.index).to_numpy(dtype=float)
    q = float(s @ S @ s)
    return {"moves": pd.Series(-loss * S @ s / q, index=correlation.index), "distance": float(loss / np.sqrt(q)),
            "repaired": repaired}


def _back(d, months):
    k = d.month - 1 - months
    return date(d.year + k // 12, k % 12 + 1, d.day)


def bond(coupon, f, maturity, clean, settle=date(2026, 10, 30)):
    maturity = date.fromisoformat(maturity)
    dates = [maturity]
    while _back(dates[-1], 12 // f) > settle:
        dates.append(_back(dates[-1], 12 // f))
    dates.reverse()
    w = (dates[0] - settle).days / (dates[0] - _back(dates[0], 12 // f)).days
    t = (w + np.arange(len(dates))) / f
    cash = np.full(len(dates), 100 * coupon / f)
    cash[-1] += 100
    dirty = clean + 100 * coupon / f * (1 - w)
    y = brentq(lambda v: np.sum(cash * (1 + v / f) ** (-f * t)) - dirty, -0.5, 2.0, xtol=1e-14)
    pv = cash * (1 + y / f) ** (-f * t)
    return dirty, float(np.sum(t * pv) / dirty / (1 + y / f))


positions = pd.read_csv("iyer_positions.csv")
closes = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
bonds = pd.read_csv("bonds.csv").set_index("bond_id")
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
currencies = positions.set_index("holding")["currency"]
values, durations = {}, {}
for p in positions.itertuples():
    if p.kind == "share":
        values[p.holding] = p.quantity * closes[p.holding].iloc[-1] * usd[p.currency].iloc[-1]
    elif p.kind == "bond":
        b = bonds.loc[p.holding]
        dirty, durations[p.holding] = bond(b.coupon_rate, int(b.coupons_per_year), b.maturity_date, b.clean_price)
        values[p.holding] = p.quantity * dirty / 100
    else:
        values[p.holding] = p.quantity * nav[p.holding].iloc[-1]
values = pd.Series(values)
total = values.sum()

library = ["bear", "high_volatility", "regime_change", "rate_shock", "liquidity_crisis"]
histories = {name: pd.read_parquet(f"{name}_prices.parquet") for name in library}
quarters = {name: worst_window(values, currencies, histories[name], fx_rates, "USD", 63) for name in library}
years = {name: worst_window(values, currencies, histories[name], fx_rates, "USD", 252) for name in library}
worst = min(quarters, key=lambda name: quarters[name]["pnl"])

shares = positions.loc[positions["kind"] == "share", "holding"]
beta = pd.Series({h: pd.concat([closes[h].pct_change(), index], axis=1).dropna().cov().iloc[0, 1] / index.var() for h in shares})
sensitivities = pd.Series({"equity": (values[shares] * beta).sum(),
                           "rates": -sum(durations[h] * values[h] for h in durations),
                           "sterling": values[currencies == "GBP"].sum(), "gold": values["KGLD"]})
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
ten = curves[(curves["currency"] == "USD") & (curves["tenor"] == "10Y")].set_index("date")["yield"]
gold = pd.read_csv("commodities.csv", parse_dates=["date"]).query("commodity == 'gold'").set_index("date")["price_usd"]
factors = pd.DataFrame({"equity": index, "rates": ten.diff(), "sterling": usd["GBP"].pct_change(),
                        "gold": gold.pct_change()}).dropna()
crisis = factors.corr()
for a, b, rho in (("equity", "rates", -0.5), ("equity", "sterling", 0.8), ("rates", "sterling", 0.5)):
    crisis.loc[a, b] = crisis.loc[b, a] = rho
result = crisis_reverse_stress(sensitivities, factors.std() * np.sqrt(63), crisis, total / 3)

FINDINGS = {
    "worst_environment": worst,
    "worst_quarter_pnl": quarters[worst]["pnl"] / total,
    "worst_year_pnl": min(y["pnl"] for y in years.values()) / total,
    "third_within_a_year": bool(min(y["pnl"] for y in years.values()) <= -total / 3),
    "k_crisis": result["distance"],
    "crisis_equity": float(result["moves"]["equity"]),
}
q = quarters[worst]
report = f"""# The Iyer Family Trust: the worst quarter in the library, and the committee's crisis

## Method
Today's holdings (USD {total:,.0f}) replayed over every 63-day and 252-day window of the firm's five synthetic crisis
histories, with exchange rates from the same dates and the bonds and gold held. The reverse stress finds the most likely
moves of equities, dollar yields, sterling and gold that lose a third over a quarter, under the committee's crisis
correlations after repairing them to a valid matrix ({'repair needed' if result['repaired'] else 'no repair needed'}).

## Results
The worst quarter is in the {worst} history, {q['start'].date()} to {q['end'].date()}: {FINDINGS['worst_quarter_pnl']:.1%} of
the trust. The worst year loses {FINDINGS['worst_year_pnl']:.1%}. Under the crisis matrix a third in a quarter needs equities
{FINDINGS['crisis_equity']:+.1%}, yields {result['moves']['rates'] * 1e4:+.0f} bps and sterling {result['moves']['sterling']:+.1%}:
{FINDINGS['k_crisis']:.2f} standard deviations from no change.

## Limitations
A stress test is not a forecast and the distance is not a probability anyone should quote: crises are not normal days.
The histories are synthetic, bonds and gold are held still in the replays, the holdings are today's, and the crisis
matrix is a judgement that had to be repaired before it could be used.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
print(FINDINGS)
