import json
import math

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm

from vh_curves import TENORS, accrued_interest, bootstrap_curve, cash_flows, discount_factor, quotes_on


def bsm(kind, spot, strike, years, rate, vol, income):
    """Black-Scholes-Merton price and delta."""
    d1 = (math.log(spot / strike) + (rate - income + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    carry, disc = math.exp(-income * years), math.exp(-rate * years)
    if kind == "call":
        return spot * carry * norm.cdf(d1) - strike * disc * norm.cdf(d2), carry * norm.cdf(d1)
    return strike * disc * norm.cdf(-d2) - spot * carry * norm.cdf(-d1), -carry * norm.cdf(-d1)


def smile_vol(quotes, spot, years, rate, income, strike):
    """Implied volatility at `strike`, straight lines between the quotes' own implied volatilities."""
    sheet = quotes.sort_values("strike")
    vols = [brentq(lambda v: bsm(k, spot, K, years, rate, v, income)[0] - p, 1e-6, 5.0, xtol=1e-14)
            for K, k, p in zip(sheet["strike"], sheet["kind"], sheet["price"])]
    strikes = sheet["strike"].to_numpy(dtype=float)
    if not strikes[0] <= strike <= strikes[-1]:
        raise ValueError(f"strike {strike} is outside the quoted range")
    return float(np.interp(strike, strikes, vols))


def collar_value(spot, years, rate, income, put_strike, put_vol, call_strike, call_vol):
    """One share, a bought put and a sold call, each at its own volatility."""
    return (spot + bsm("put", spot, put_strike, years, rate, put_vol, income)[0]
            - bsm("call", spot, call_strike, years, rate, call_vol, income)[0])


def _curve(quotes, shifts):
    moved = {tenor: value + (shifts or {}).get(tenor, 0.0) for tenor, value in quotes.items()}
    return bootstrap_curve(moved, "GBP")


def liabilities_value(bills, quotes, settle, shifts=None):
    """The bills discounted on the (shifted) sterling curve at calendar days / 365."""
    curve = _curve(quotes, shifts)
    years = [(pd.Timestamp(b["date"]) - pd.Timestamp(settle)).days / 365 for b in bills]
    return float(sum(b["amount"] * discount_factor(curve, t) for b, t in zip(bills, years)))


def _bond(bonds, bond_id, quotes, settle):
    """Times, flows and the Z-spread that reprices today's dirty price on today's curve."""
    row = bonds.set_index("bond_id").loc[bond_id]
    args = (row["coupon_rate"], int(row["coupons_per_year"]), row["maturity_date"], settle)
    times, flows = cash_flows(*args)
    dirty = row["clean_price"] + accrued_interest(*args)
    discounted = flows * discount_factor(_curve(quotes, None), times)
    spread = brentq(lambda s: float((discounted * np.exp(-s * times)).sum()) - dirty, -0.5, 2.0, xtol=1e-15)
    return times, flows, spread


def ladder_value(ladder, bonds, quotes, settle, shifts=None):
    """Each bond off the (shifted) curve at the Z-spread it has today."""
    curve = _curve(quotes, shifts)
    total = 0.0
    for holding in ladder:
        times, flows, spread = _bond(bonds, holding["bond_id"], quotes, settle)
        total += holding["face"] / 100 * float((flows * discount_factor(curve, times) * np.exp(-spread * times)).sum())
    return total


def dv01(value):
    """Loss for every quote up one basis point, as the average of the moves up and down."""
    return -(value({t: 1e-4 for t in TENORS}) - value({t: -1e-4 for t in TENORS})) / 2


SETTLE = "2026-10-30"
family = json.load(open("penrose.json"))
bonds = pd.read_csv("bonds.csv")
quotes = quotes_on(pd.read_csv("yield_curves.csv"), "GBP", SETTLE)
ladder, bills = family["ladder"], family["liabilities"]
ladder_at = lambda shifts: ladder_value(ladder, bonds, quotes, SETTLE, shifts)  # noqa: E731
bills_at = lambda shifts: liabilities_value(bills, quotes, SETTLE, shifts)  # noqa: E731
surplus_at = lambda shifts: ladder_at(shifts) - bills_at(shifts)  # noqa: E731

gap = dv01(ladder_at) - dv01(bills_at)
gilt_dv01 = dv01(lambda shifts: ladder_value([{"bond_id": "VHB019", "face": 100}], bonds, quotes, SETTLE, shifts))
steepener = {"3M": -0.005, "6M": -0.005, "1Y": -0.005, "2Y": -0.005, "5Y": 0.0, "10Y": 0.005, "30Y": 0.0075}
pd_by_bond = {}
for bond_id in ("VHB023", "VHB024"):
    times, _, spread = _bond(bonds, bond_id, quotes, SETTLE)
    pd_by_bond[bond_id] = 1 - math.exp(-spread / 0.6 * times[-1])

FINDINGS = {
    "liabilities_value": bills_at(None),
    "ladder_value": ladder_at(None),
    "surplus": surplus_at(None),
    "dv01_ladder": dv01(ladder_at),
    "dv01_liabilities": dv01(bills_at),
    "hedge_face_2033": -100 * gap / gilt_dv01,
    "parallel_up_surplus_change": surplus_at({t: 0.01 for t in TENORS}) - surplus_at(None),
    "parallel_down_surplus_change": surplus_at({t: -0.01 for t in TENORS}) - surplus_at(None),
    "parallel_up_dv01_estimate": -100 * gap,
    "steepener_surplus_change": surplus_at(steepener) - surplus_at(None),
    "fairlight_pd_2031": pd_by_bond["VHB024"],
    "credit_expected_loss": sum(h["face"] * 0.6 * pd_by_bond[h["bond_id"]] for h in ladder if h["bond_id"] in pd_by_bond),
}
print({k: round(v, 4) for k, v in FINDINGS.items()})
