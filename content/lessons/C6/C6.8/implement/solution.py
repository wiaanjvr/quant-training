from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import brentq


def _months_back(d, months):
    m = d.month - 1 - months
    return date(d.year + m // 12, m % 12 + 1, d.day)


def _flows(coupon, frequency, maturity, settle):
    """Times in years and cash flows per 100 of the remaining payments, w and the accrued interest."""
    settle, maturity = date.fromisoformat(str(settle)[:10]), date.fromisoformat(str(maturity)[:10])
    step = 12 // frequency
    dates = [maturity]
    while _months_back(dates[-1], step) > settle:
        dates.append(_months_back(dates[-1], step))
    dates.reverse()
    previous = _months_back(dates[0], step)
    w = (dates[0] - settle).days / (dates[0] - previous).days
    t = (w + np.arange(len(dates))) / frequency
    cash = np.full(len(dates), 100 * coupon / frequency)
    cash[-1] += 100
    return t, cash, w, 100 * coupon / frequency * (1 - w)


def dirty_price(coupon, frequency, maturity, settle, y):
    t, cash, _, _ = _flows(coupon, frequency, maturity, settle)
    return float(np.sum(cash * (1 + y / frequency) ** (-frequency * t)))


def bond_risk(coupon, frequency, maturity, clean, settle):
    """Accrued, dirty, yield, modified duration, convexity and years to the last payment."""
    t, cash, _, accrued = _flows(coupon, frequency, maturity, settle)
    dirty = clean + accrued
    f = frequency
    y = brentq(lambda v: np.sum(cash * (1 + v / f) ** (-f * t)) - dirty, -0.5 * f, 2.0, xtol=1e-14)
    pv = cash * (1 + y / f) ** (-f * t)
    return {"accrued": accrued, "dirty": dirty, "ytm": y,
            "duration": float(np.sum(t * pv) / dirty / (1 + y / f)),
            "convexity": float(np.sum(t * (t + 1 / f) * pv) / dirty / (1 + y / f) ** 2),
            "maturity": float(t[-1])}


def government_spread(ytm, maturity, par_yields):
    tenors = {"1Y": 1.0, "2Y": 2.0, "5Y": 5.0, "10Y": 10.0, "30Y": 30.0}
    return ytm - float(np.interp(maturity, list(tenors.values()), [par_yields[k] for k in tenors]))


def expected_loss(dirty_value, face, pd, recovery=0.40):
    return pd * (dirty_value - recovery * face)


def currency_split(weights, local_returns, fx_returns, currencies):
    """Euler split of the linear model's volatility into the holdings and the currencies."""
    exposure = weights.groupby(currencies.reindex(weights.index)).sum().reindex(fx_returns.columns).fillna(0.0)
    joint = pd.concat([local_returns[weights.index], fx_returns.add_prefix("fx:")], axis=1).dropna()
    x = pd.concat([weights, exposure.add_prefix("fx:")])
    cov = joint.cov() * 252
    sigma = float(np.sqrt(x @ cov @ x))
    parts = x * (cov @ x) / sigma
    return {"volatility": sigma, "assets": float(parts[weights.index].sum()),
            "currencies": pd.Series(parts.filter(like="fx:").to_numpy(), index=fx_returns.columns)}


bonds = pd.read_csv("bonds.csv").set_index("bond_id")
curves = pd.read_csv("yield_curves.csv")
today = curves[curves["date"] == "2026-10-30"]
for bond_id in ("VHB021", "VHB026", "VHB030"):
    b = bonds.loc[bond_id]
    risk = bond_risk(b.coupon_rate, b.coupons_per_year, b.maturity_date, b.clean_price, b.price_date)
    par = today[today["currency"] == b.currency].set_index("tenor")["yield"]
    spread = government_spread(risk["ytm"], risk["maturity"], par)
    loss = expected_loss(risk["dirty"], 100, {"AAA": 0.0001, "BBB": 0.0018, "B": 0.035}[b.rating])
    print(bond_id, b.issuer, {k: round(v, 4) for k, v in risk.items()}, f"spread {spread * 1e4:.0f} bps, EL {loss:.3f} per 100")
