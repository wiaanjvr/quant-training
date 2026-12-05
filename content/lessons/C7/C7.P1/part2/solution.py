import math

import numpy as np
import pandas as pd
from scipy.stats import norm

from vh_curves import TENORS, bootstrap_curve, cash_flows, discount_factor, quotes_on


def _present_values(bond, quotes, settle, spread):
    times, flows = cash_flows(bond["coupon"], bond["frequency"], bond["maturity"], settle)
    curve = bootstrap_curve(quotes, bond["currency"])
    return times, flows * discount_factor(curve, times) * np.exp(-spread * times)


def bond_price(bond, quotes, settle, spread=0.0):
    """Dirty price per 100 off the curve built from `quotes`, with a continuously compounded spread."""
    return float(_present_values(bond, quotes, settle, spread)[1].sum())


def bond_risk(bond, quotes, settle, spread=0.0):
    """Price, duration and convexity to a parallel zero-curve shift, and C7.3's key-rate durations."""
    times, pv = _present_values(bond, quotes, settle, spread)
    price = pv.sum()
    krd = {}
    for tenor in TENORS:
        up = bond_price(bond, {**quotes, tenor: quotes[tenor] + 1e-4}, settle, spread)
        down = bond_price(bond, {**quotes, tenor: quotes[tenor] - 1e-4}, settle, spread)
        krd[tenor] = -(up - down) / (2 * price * 1e-4)
    return {"price": float(price), "duration": float((times * pv).sum() / price),
            "convexity": float((times**2 * pv).sum() / price), "krd": krd}


def bond_shock(bond, quotes, settle, shift, spread=0.0):
    """Change in dirty price for a parallel zero-curve shift: full revaluation, and duration with convexity."""
    risk = bond_risk(bond, quotes, settle, spread)
    full = bond_price(bond, quotes, settle, spread + shift) - risk["price"]
    estimate = risk["price"] * (-risk["duration"] * shift + 0.5 * risk["convexity"] * shift**2)
    return full, estimate


def option_rate(quotes, currency, settle, expiry):
    """Calendar years to expiry and the continuously compounded zero rate to then."""
    years = (pd.Timestamp(expiry) - pd.Timestamp(settle)).days / 365
    return years, float(-np.log(discount_factor(bootstrap_curve(quotes, currency), years)) / years)


def option_risk(kind, spot, strike, years, rate, vol, income=0.0):
    """Black-Scholes-Merton price and Greeks per unit (theta per year)."""
    root = math.sqrt(years)
    d1 = (math.log(spot / strike) + (rate - income + vol**2 / 2) * years) / (vol * root)
    d2 = d1 - vol * root
    carry, disc, density = math.exp(-income * years), math.exp(-rate * years), norm.pdf(d1)
    common = {"gamma": carry * density / (spot * vol * root), "vega": spot * carry * density * root}
    decay = -spot * carry * density * vol / (2 * root)
    if kind == "call":
        return {"price": spot * carry * norm.cdf(d1) - strike * disc * norm.cdf(d2), "delta": carry * norm.cdf(d1), **common,
                "theta": decay - rate * strike * disc * norm.cdf(d2) + income * spot * carry * norm.cdf(d1),
                "rho": strike * years * disc * norm.cdf(d2)}
    return {"price": strike * disc * norm.cdf(-d2) - spot * carry * norm.cdf(-d1), "delta": -carry * norm.cdf(-d1), **common,
            "theta": decay + rate * strike * disc * norm.cdf(-d2) - income * spot * carry * norm.cdf(-d1),
            "rho": -strike * years * disc * norm.cdf(-d2)}


def option_shock(kind, spot, strike, years, rate, vol, spot_move, vol_move, income=0.0):
    """Change in value for a proportional spot move and an absolute volatility move: full, and by the Greeks."""
    now = option_risk(kind, spot, strike, years, rate, vol, income)
    moved = option_risk(kind, spot * (1 + spot_move), strike, years, rate, vol + vol_move, income)["price"]
    d_spot = spot * spot_move
    return moved - now["price"], now["delta"] * d_spot + 0.5 * now["gamma"] * d_spot**2 + now["vega"] * vol_move


def test_parity_holds():
    for spot, strike in ((46.14, 32.0), (46.14, 50.0), (100.0, 100.0)):
        call = option_risk("call", spot, strike, 1.5, 0.03, 0.4, 0.01)["price"]
        put = option_risk("put", spot, strike, 1.5, 0.03, 0.4, 0.01)["price"]
        assert abs(call - put - (spot * math.exp(-0.015) - strike * math.exp(-0.045))) < 1e-10


def test_rho_is_the_rate_slope():
    for kind in ("call", "put"):
        h = 1e-6
        slope = (option_risk(kind, 46.14, 50.0, 1.78, 0.025 + h, 0.45)["price"] - option_risk(kind, 46.14, 50.0, 1.78, 0.025 - h, 0.45)["price"]) / (2 * h)
        assert abs(option_risk(kind, 46.14, 50.0, 1.78, 0.025, 0.45)["rho"] - slope) < 1e-5


def test_vega_is_the_volatility_slope():
    h = 1e-6
    slope = (option_risk("put", 46.14, 32.0, 1.78, 0.025, 0.45 + h)["price"] - option_risk("put", 46.14, 32.0, 1.78, 0.025, 0.45 - h)["price"]) / (2 * h)
    assert abs(option_risk("put", 46.14, 32.0, 1.78, 0.025, 0.45)["vega"] - slope) < 1e-5


settle, expiry = "2026-10-30", "2028-08-10"
years, rate = option_rate(quotes_on(pd.read_csv("yield_curves.csv"), "EUR", settle), "EUR", settle, expiry)
for kind, strike in (("put", 32.0), ("call", 50.0)):
    risk = option_risk(kind, 46.14, strike, years, rate, 0.4549)
    print(kind, strike, {k: round(v, 4) for k, v in risk.items()})
    print("  30% fall, volatility +10 points: full {:.4f}, estimate {:.4f}".format(*option_shock(kind, 46.14, strike, years, rate, 0.4549, -0.3, 0.10)))
