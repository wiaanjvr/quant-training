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


def _moved_market(market, scenario):
    """A shocked copy of the market; nothing given is changed."""
    scenario = scenario or {}
    quotes = {k: v + scenario.get("quotes", {}).get(k, 0.0) for k, v in market["quotes"].items()}
    spots = {k: v * (1 + scenario.get("spot", {}).get(k, 0.0)) for k, v in market["spots"].items()}
    vols = {k: v + scenario.get("vol", {}).get(k, 0.0) for k, v in market["vols"].items()}
    return quotes, spots, vols, market.get("income", {})


def revalue(position, market, scenario=None):
    """The position's value in the market's currency, after the scenario if one is given."""
    quotes, spots, vols, income = _moved_market(market, scenario)
    settle, currency = market["settle"], market["currency"]
    total = 0.0
    for item in position:
        if item["type"] == "share":
            total += item["quantity"] * spots[item["underlying"]]
        elif item["type"] == "option":
            years, rate = option_rate(quotes, currency, settle, item["expiry"])
            name = item["underlying"]
            total += item["quantity"] * option_risk(item["kind"], spots[name], item["strike"], years, rate, vols[name],
                                                    income.get(name, 0.0))["price"]
        elif item["type"] == "bond":
            bond = {"currency": currency, "coupon": item["coupon"], "frequency": item["frequency"], "maturity": item["maturity"]}
            total += item["face"] / 100 * bond_price(bond, quotes, settle, item.get("spread", 0.0))
        else:
            raise ValueError(f"unknown instrument type {item['type']!r}")
    return total


curves = pd.read_csv("yield_curves.csv")
SETTLE = "2026-10-30"
isobel = [{"type": "share", "underlying": "HLD", "quantity": 1_500_000},
          {"type": "option", "underlying": "HLD", "kind": "put", "strike": 32.0, "expiry": "2028-08-10", "quantity": 1_500_000},
          {"type": "option", "underlying": "HLD", "kind": "call", "strike": 50.0, "expiry": "2028-08-10", "quantity": -1_500_000}]
eur = {"settle": SETTLE, "currency": "EUR", "quotes": quotes_on(curves, "EUR", SETTLE), "spots": {"HLD": 46.14}, "vols": {"HLD": 0.4549}}
crash = {"spot": {"HLD": -0.30}, "vol": {"HLD": 0.15}}
okafor = [{"type": "bond", "coupon": 0.03875, "frequency": 2, "maturity": "2034-04-15", "spread": 0.0, "face": 8_000_000},
          {"type": "bond", "coupon": 0.03625, "frequency": 2, "maturity": "2029-04-15", "spread": 0.0, "face": -21_950_000}]
usd = {"settle": SETTLE, "currency": "USD", "quotes": quotes_on(curves, "USD", SETTLE), "spots": {}, "vols": {}}
parallel = {"quotes": {tenor: 0.01 for tenor in usd["quotes"]}}
steepener = {"quotes": {"3M": -0.005, "6M": -0.005, "1Y": -0.005, "2Y": -0.005, "5Y": 0.0, "10Y": 0.005, "30Y": 0.0075}}

isobel_value, okafor_value = revalue(isobel, eur), revalue(okafor, usd)
FINDINGS = {
    "isobel_value": isobel_value,
    "isobel_crash": revalue(isobel, eur, crash) - isobel_value,
    "shares_crash": revalue(isobel[:1], eur, crash) - revalue(isobel[:1], eur),
    "okafor_value": okafor_value,
    "okafor_parallel": revalue(okafor, usd, parallel) - okafor_value,
    "okafor_steepener": revalue(okafor, usd, steepener) - okafor_value,
    "explanation": "Full revaluation sees the collar's puts pay in a crash and the hedged Treasuries lose when the curve "
                   "steepens; each figure is one scenario in one model, not a forecast.",
}
print({k: (round(v) if isinstance(v, float) else v) for k, v in FINDINGS.items()})
