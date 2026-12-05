import json
import math

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from qcheck import check, expect

SETTLE = "2026-10-30"
CURVES = pd.read_csv("yield_curves.csv")
BONDS = pd.read_csv("bonds.csv")
FAM = json.load(open("penrose.json"))
TEN = ["3M", "6M", "1Y", "2Y", "5Y", "10Y", "30Y"]
STEEP = {"3M": -0.005, "6M": -0.005, "1Y": -0.005, "2Y": -0.005, "5Y": 0.0, "10Y": 0.005, "30Y": 0.0075}
FIELDS = {k: "number" for k in ("liabilities_value", "ladder_value", "surplus", "dv01_ladder", "dv01_liabilities", "hedge_face_2033",
                                "parallel_up_surplus_change", "parallel_down_surplus_change", "steepener_surplus_change",
                                "fairlight_pd_2031", "credit_expected_loss", "parallel_up_dv01_estimate")}


def quotes(day=SETTLE, currency="GBP"):
    q = CURVES[(CURVES.currency == currency) & (CURVES.date == day)]
    return {t: float(y) for t, y in zip(q.tenor, q["yield"])}


def disc(q, shifts=None):
    q = {k: v + (shifts or {}).get(k, 0.0) for k, v in q.items()}
    known = {0.25: 1 / (1 + q["3M"] * 0.25), 0.5: 1 / (1 + q["6M"] * 0.5)}   # GBP: ACT/365, so tau = t
    running = 0.0
    for T in [k / 2 for k in range(1, 61)]:
        if T >= 1:
            c = np.interp(T, [1, 2, 5, 10, 30], [q[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")]) / 2
            known[T] = (1 - c * running) / (1 + c)
        running += known[T]
    ts = np.array([0.0] + sorted(known))
    ls = np.log(np.array([1.0] + [known[t] for t in ts[1:]]))
    fwd = (ls[-2] - ls[-1]) / (ts[-1] - ts[-2])
    return lambda t: np.exp(np.where(np.asarray(t) <= ts[-1], np.interp(t, ts, ls), ls[-1] - fwd * (np.asarray(t) - ts[-1])))


def bills_value(bills, q, settle, shifts=None):
    P = disc(q, shifts)
    return float(sum(b["amount"] * P((pd.Timestamp(b["date"]) - pd.Timestamp(settle)).days / 365) for b in bills))


def bond_terms(bond_id, q, settle):
    b = BONDS.set_index("bond_id").loc[bond_id]
    f, step, s = int(b.coupons_per_year), pd.DateOffset(months=12 // int(b.coupons_per_year)), pd.Timestamp(settle)
    dates = [pd.Timestamp(b.maturity_date)]
    while dates[0] - step > s:
        dates.insert(0, dates[0] - step)
    w = (dates[0] - s).days / (dates[0] - (dates[0] - step)).days
    t = (w + np.arange(len(dates))) / f
    cf = np.full(len(dates), 100 * b.coupon_rate / f)
    cf[-1] += 100
    dirty = b.clean_price + 100 * b.coupon_rate / f * (1 - w)
    base = cf * disc(q)(t)
    z = brentq(lambda z: float((base * np.exp(-z * t)).sum()) - dirty, -0.5, 2.0, xtol=1e-15)
    return t, cf, z


def ladder_val(ladder, q, settle, shifts=None):
    P = disc(q, shifts)
    total = 0.0
    for h in ladder:
        t, cf, z = bond_terms(h["bond_id"], q, settle)
        total += h["face"] / 100 * float((cf * P(t) * np.exp(-z * t)).sum())
    return total


def dv01(fn):
    return -(fn({k: 1e-4 for k in TEN}) - fn({k: -1e-4 for k in TEN})) / 2


Q = quotes()


@check("The bills on the sterling curve", concept="fi.curve_shapes",
       feedback="Each bill at the curve's discount factor for its calendar days from settlement over 365, the curve rebuilt "
       "from the quotes after any shifts.")
def bills(s):
    for shifts in (None, {"2Y": 0.003, "10Y": -0.002}):
        expect.close(s.call("liabilities_value", FAM["liabilities"], Q, SETTLE, shifts), bills_value(FAM["liabilities"], Q, SETTLE, shifts),
                     tol=0.01, what=f"liabilities_value(the Penroses' bills, quotes, '{SETTLE}', {shifts})")


@check("The ladder at its own spreads", concept="fi.credit_spread",
       feedback="Solve each bond's Z-spread on today's curve so that it reprices clean plus accrued; value it off the shifted "
       "curve at that spread. With no shift the ladder is worth its market dirty value.")
def ladder(s):
    for shifts in (None, {k: 0.01 for k in TEN}, STEEP):
        expect.close(s.call("ladder_value", FAM["ladder"], BONDS, Q, SETTLE, shifts), ladder_val(FAM["ladder"], Q, SETTLE, shifts),
                     rel=1e-6, what=f"ladder_value(the Penroses' ladder, bonds, quotes, '{SETTLE}', {shifts})")


@check("FINDINGS: values, DV01s and the hedge", concept="deriv.duration_hedging",
       feedback="DV01 is minus the average of the changes for every quote up and down one basis point. The 2033 gilt's DV01 per "
       "100 is measured the same way at its own spread; the face is -100 x (ladder DV01 - bills DV01) / that, negative to sell.")
def values(s):
    found = s.findings(FIELDS)
    lv, bv = ladder_val(FAM["ladder"], Q, SETTLE), bills_value(FAM["liabilities"], Q, SETTLE)
    dl = dv01(lambda sh: ladder_val(FAM["ladder"], Q, SETTLE, sh))
    db = dv01(lambda sh: bills_value(FAM["liabilities"], Q, SETTLE, sh))
    g = dv01(lambda sh: ladder_val([{"bond_id": "VHB019", "face": 100}], Q, SETTLE, sh))
    for key, want, tol in (("liabilities_value", bv, 0.01), ("ladder_value", lv, 2.0), ("surplus", lv - bv, 2.0),
                           ("dv01_ladder", dl, 1e-4), ("dv01_liabilities", db, 1e-4), ("hedge_face_2033", -100 * (dl - db) / g, 0.5)):
        expect.close(found[key], want, tol=tol, what=f'FINDINGS["{key}"]')


@check("FINDINGS: the rate scenarios", concept="fi.duration_approximation",
       feedback="Each change is the surplus (ladder less bills) after the scenario less the surplus today, both sides repriced "
       "off the rebuilt curve, the bonds at their own spreads. The steepener is the one in the brief, not one from history.")
def scenarios(s):
    found = s.findings(FIELDS)
    surplus = lambda sh: ladder_val(FAM["ladder"], Q, SETTLE, sh) - bills_value(FAM["liabilities"], Q, SETTLE, sh)  # noqa: E731
    base = surplus(None)
    for key, sh in (("parallel_up_surplus_change", {k: 0.01 for k in TEN}), ("parallel_down_surplus_change", {k: -0.01 for k in TEN}),
                    ("steepener_surplus_change", STEEP)):
        expect.close(found[key], surplus(sh) - base, tol=1.0, what=f'FINDINGS["{key}"]')
    dl = dv01(lambda sh: ladder_val(FAM["ladder"], Q, SETTLE, sh))
    db = dv01(lambda sh: bills_value(FAM["liabilities"], Q, SETTLE, sh))
    expect.close(found["parallel_up_dv01_estimate"], -100 * (dl - db), tol=0.05, what='FINDINGS["parallel_up_dv01_estimate"]')


@check("FINDINGS: Fairlight's credit", concept="fi.default_probability",
       feedback="Hazard = Z-spread / (1 - 0.4); probability of default before the last payment = 1 - exp(-hazard x its time in "
       "years). Expected loss sums face x 0.6 x that probability over both Fairlight bonds. Risk-neutral, not a forecast.")
def credit(s):
    found = s.findings(FIELDS)
    p = {}
    for b in ("VHB023", "VHB024"):
        t, _, z = bond_terms(b, Q, SETTLE)
        p[b] = 1 - math.exp(-z / 0.6 * t[-1])
    expect.close(found["fairlight_pd_2031"], p["VHB024"], tol=1e-8, what='FINDINGS["fairlight_pd_2031"]')
    expect.close(found["credit_expected_loss"], 300_000 * 0.6 * p["VHB023"] + 250_000 * 0.6 * p["VHB024"], tol=0.01, what='FINDINGS["credit_expected_loss"]')


@check("Hidden check", hidden=True, category="numerical", concept="fi.ytm",
       feedback="A hidden ladder holds long gilts and a sub-investment-grade bond, priced on another date's curve and moved "
       "by a scenario that changes only some tenors. Each bond keeps the spread it had on that date, and the curve is rebuilt "
       "after the move.")
def hidden_ladder(s):
    ladder = [{"bond_id": "VHB021", "face": 500_000}, {"bond_id": "VHB029", "face": 200_000}, {"bond_id": "VHB022", "face": 150_000}]
    q = quotes("2025-06-30")
    for sh in (None, {"5Y": 0.004, "30Y": -0.003}):
        expect.close(s.call("ladder_value", ladder, BONDS, q, SETTLE, sh), ladder_val(ladder, q, SETTLE, sh), rel=1e-6,
                     what="ladder_value(a hidden ladder, another curve, ...)")


@check("Hidden check", hidden=True, category="edge", concept="fi.curve_shapes",
       feedback="Hidden bills fall due beyond the last quote and within the first three months; the curve's discount factors "
       "must be used as C7.3 builds them, including the forward extended past thirty years.")
def hidden_bills(s):
    bills = [{"date": "2026-12-15", "amount": 40_000}, {"date": "2040-03-01", "amount": 250_000}, {"date": "2061-01-31", "amount": 1_000_000}]
    for sh in (None, {"30Y": 0.01}):
        expect.close(s.call("liabilities_value", bills, Q, SETTLE, sh), bills_value(bills, Q, SETTLE, sh), tol=0.01,
                     what="liabilities_value(hidden bills, ...)")
