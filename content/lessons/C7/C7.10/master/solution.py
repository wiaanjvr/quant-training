from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import brentq


def months_before(day, months):
    start = date.fromisoformat(day)
    month, year = start.month - months, start.year
    while month < 1:
        month, year = month + 12, year - 1
    return date(year, month, start.day).isoformat()


def days_between(start, end):
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def schedule(per_year, maturity, settle):
    step = 12 // per_year
    dates = [maturity]
    while months_before(dates[-1], step) > settle:
        dates.append(months_before(dates[-1], step))
    dates.reverse()
    return dates, months_before(dates[0], step)


def cash_flows(coupon, per_year, maturity, settle):
    """C7.1: times (w + k) / f in years and payments per 100; and the accrued interest."""
    dates, previous = schedule(per_year, maturity, settle)
    w = days_between(settle, dates[0]) / days_between(previous, dates[0])
    flows = np.full(len(dates), 100 * coupon / per_year)
    flows[-1] += 100
    return (w + np.arange(len(dates))) / per_year, flows, 100 * coupon / per_year * (1 - w)


def bond_state(bond, settle):
    """Times, flows, frequency, own yield and dirty price of one bond from its clean price."""
    f = int(bond["coupons_per_year"])
    times, flows, accrued = cash_flows(bond["coupon_rate"], f, bond["maturity_date"], settle)
    dirty = bond["clean_price"] + accrued
    price = lambda y: float((flows * (1 + y / f) ** (-f * times)).sum())  # noqa: E731
    ytm = brentq(lambda y: price(y) - dirty, -0.9 * f, 5.0, xtol=1e-15)
    return times, flows, f, ytm, dirty, price


def dv01_per_100(bond, settle):
    """C7.2: modified duration x dirty price x 0.0001."""
    times, flows, f, ytm, dirty, _ = bond_state(bond, settle)
    pv = flows * (1 + ytm / f) ** (-f * times)
    modified = (times * pv).sum() / pv.sum() / (1 + ytm / f)
    return modified * dirty * 1e-4


def hedge_face(position_face, position_bond, hedge_bond, bonds, settle):
    terms = bonds.set_index("bond_id")
    return position_face * dv01_per_100(terms.loc[position_bond], settle) / dv01_per_100(terms.loc[hedge_bond], settle)


def shock_change(holdings, bonds, settle, move_2y, move_10y):
    """Full revaluation of the holdings when yields move by maturity, 2Y to 10Y linearly (C7.2)."""
    terms = bonds.set_index("bond_id")
    change = 0.0
    for bond_id, face in holdings.items():
        times, flows, f, ytm, dirty, price = bond_state(terms.loc[bond_id], settle)
        span = min(max((times[-1] - 2) / 8, 0.0), 1.0)
        move = move_2y + span * (move_10y - move_2y)
        change += face / 100 * (price(ytm + move) - dirty)
    return change


SETTLE = "2026-10-30"
bonds = pd.read_csv("bonds.csv")
shock = pd.read_csv("rate_shock_market.csv").set_index("date")
m2 = shock.loc["2024-11-06", "yield_usd_2y"] - shock.loc["2024-08-07", "yield_usd_2y"]
m10 = shock.loc["2024-11-06", "yield_usd_10y"] - shock.loc["2024-08-07", "yield_usd_10y"]

position = {"VHB035": 8_000_000.0}
face_2029 = hedge_face(8_000_000, "VHB035", "VHB033", bonds, SETTLE)
face_2056 = hedge_face(8_000_000, "VHB035", "VHB038", bonds, SETTLE)

INDEX, STRIKE, PREMIUM, EQUITY = 1139.57, 1026.0, 68.37, 12_000_000.0
units = EQUITY / INDEX
end = 0.75 * INDEX
FINDINGS = {
    "face_2029": face_2029,
    "face_2056": face_2056,
    "shock_unhedged": shock_change(position, bonds, SETTLE, m2, m10),
    "shock_hedged_2029": shock_change({**position, "VHB033": -face_2029}, bonds, SETTLE, m2, m10),
    "shock_hedged_2056": shock_change({**position, "VHB038": -face_2056}, bonds, SETTLE, m2, m10),
    "parallel_hedged_2029": shock_change({**position, "VHB033": -face_2029}, bonds, SETTLE, 0.01, 0.01),
    "put_cost": units * PREMIUM,
    "loss_unhedged_25": units * (end - INDEX),
    "loss_hedged_25": units * (end - INDEX + max(STRIKE - end, 0.0) - PREMIUM),
    "breakeven_fall": 1 - (STRIKE - PREMIUM) / INDEX,
    "explanation": "Each hedge removes one named risk: the bond hedge a parallel move in yields, not a change in the curve's "
                   "shape; the put falls beyond 10%, for about 6% of the equity every year.",
}
print({k: (round(v) if isinstance(v, float) and abs(v) > 1 else v) for k, v in FINDINGS.items()})
