import json
import math

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm

from qcheck import check, expect, short



S, Q, X, N = 46.14, 0.01, 0.8675617, 1_500_000
T28, R28, T27, R27 = 650 / 365, 0.0253878, 364 / 365, 0.0233126
Q28, Q27 = pd.read_csv("hld_quotes_2028.csv"), pd.read_csv("hld_quotes_2027.csv")
def price(kind, s, K, T, r, v, q):
    F = s * math.exp((r - q) * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    c = math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    return c if kind == "call" else c - math.exp(-r * T) * (F - K)


def vol_at(sheet, s, T, r, q, K):
    pts = sorted((float(k), brentq(lambda v: price(kind, s, k, T, r, v, q) - p, 1e-6, 5.0, xtol=1e-14))
                 for k, kind, p in zip(sheet.strike, sheet.kind, sheet.price))
    return float(np.interp(K, [a for a, _ in pts], [b for _, b in pts]))


def V(s, vp, vc):
    return s + price("put", s, 32.0, T28, R28, vp, Q) - price("call", s, 50.0, T28, R28, vc, Q)





SETTLE = "2026-10-30"
CURVES = pd.read_csv("yield_curves.csv")
BONDS = pd.read_csv("bonds.csv")
FAM = json.load(open("penrose.json"))
TEN = ["3M", "6M", "1Y", "2Y", "5Y", "10Y", "30Y"]
STEEP = {"3M": -0.005, "6M": -0.005, "1Y": -0.005, "2Y": -0.005, "5Y": 0.0, "10Y": 0.005, "30Y": 0.0075}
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


QGBP = quotes()




def eur_disc(q):
    known = {0.25: 1 / (1 + q["3M"] * 0.25 * 365 / 360), 0.5: 1 / (1 + q["6M"] * 0.5 * 365 / 360)}
    running = 0.0
    for T in range(1, 31):
        c = np.interp(T, [1, 2, 5, 10, 30], [q[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")])
        known[float(T)] = (1 - c * running) / (1 + c)
        running += known[float(T)]
    ts = np.array([0.0] + sorted(known))
    ls = np.log(np.array([1.0] + [known[t] for t in ts[1:]]))
    fwd = (ls[-2] - ls[-1]) / (ts[-1] - ts[-2])
    return lambda t: np.exp(np.where(np.asarray(t) <= ts[-1], np.interp(t, ts, ls), ls[-1] - fwd * (np.asarray(t) - ts[-1])))


def curve_for(q, currency):
    if currency == "EUR":
        return eur_disc(q)
    f = 2
    basis = 360 if currency == "USD" else 365
    known = {0.25: 1 / (1 + q["3M"] * 0.25 * 365 / basis), 0.5: 1 / (1 + q["6M"] * 0.5 * 365 / basis)}
    running = 0.0
    for T in [k / f for k in range(1, 61)]:
        if T >= 1:
            c = np.interp(T, [1, 2, 5, 10, 30], [q[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")]) / f
            known[T] = (1 - c * running) / (1 + c)
        running += known[T]
    ts = np.array([0.0] + sorted(known))
    ls = np.log(np.array([1.0] + [known[t] for t in ts[1:]]))
    fwd = (ls[-2] - ls[-1]) / (ts[-1] - ts[-2])
    return lambda t: np.exp(np.where(np.asarray(t) <= ts[-1], np.interp(t, ts, ls), ls[-1] - fwd * (np.asarray(t) - ts[-1])))


def ref_forwards(spot, bq, bc, qq, qc, settle, dates):
    Pb, Pq = curve_for(bq, bc), curve_for(qq, qc)
    out = []
    for d in dates:
        t = (pd.Timestamp(d) - pd.Timestamp(settle)).days / 365
        out.append(spot * float(Pb(t)) / float(Pq(t)))
    return out


QE, QG = quotes(SETTLE, "EUR"), quotes(SETTLE, "GBP")
INCOME = FAM["euro_income"]
FWD = ref_forwards(X, QE, "EUR", QG, "GBP", SETTLE, [x["date"] for x in INCOME])
LOCKED = sum(x["amount"] * f for x, f in zip(INCOME, FWD))
AT_SPOT = X * sum(x["amount"] for x in INCOME)
VP, VC = vol_at(Q28, S, T28, R28, Q, 32.0), vol_at(Q28, S, T28, R28, Q, 50.0)
POSITION = N * V(S, VP, VC) * X
VN = vol_at(Q27, S, T27, R27, Q, 41.5)
NEW_PUT = price("put", S, 41.5, T27, R27, VN, Q)
SURPLUS = ladder_val(FAM["ladder"], QG, SETTLE) - bills_value(FAM["liabilities"], QG, SETTLE)
DL = dv01(lambda sh: ladder_val(FAM["ladder"], QG, SETTLE, sh))
DB = dv01(lambda sh: bills_value(FAM["liabilities"], QG, SETTLE, sh))
G19 = dv01(lambda sh: ladder_val([{"bond_id": "VHB019", "face": 100}], QG, SETTLE, sh))
FIELDS = {"income_locked_gbp": "number", "income_at_spot_gbp": "number", "hedge_carry_gbp": "number",
          "fx_stress_income_unhedged_gbp": "number", "fx_stress_position_gbp": "number", "recommendation": "text", "limitations": "text"}
SECTIONS = ["Exposures", "Hedges", "Stresses", "Costs", "Recommendation", "Limitations"]


@check("Forwards by covered interest parity on the two curves", concept="deriv.fx_forwards",
       feedback="Each forward is spot x P_base(t) / P_quote(t), with t the calendar days from settlement over 365 and each "
       "discount factor off its own currency's curve; sterling per euro rises with the date because sterling pays more.")
def forwards(s):
    got = s.call("forward_rates", X, QE, "EUR", QG, "GBP", SETTLE, [x["date"] for x in INCOME])
    expect.seq_close(list(got), FWD, tol=1e-9, what="forward_rates(0.8675617, EUR quotes, 'EUR', GBP quotes, 'GBP', ...)")


@check("FINDINGS: the euro income", concept="deriv.fx_forwards",
       feedback="Locked: each payment times its own forward, summed; at spot: all the euros at 0.8675617; the carry is their "
       "difference; a 10% fall in the euro costs a tenth of the income at spot, and a tenth of the share position's sterling value.")
def income(s):
    found = s.findings(FIELDS)
    for key, want in (("income_locked_gbp", LOCKED), ("income_at_spot_gbp", AT_SPOT), ("hedge_carry_gbp", LOCKED - AT_SPOT),
                      ("fx_stress_income_unhedged_gbp", -0.1 * AT_SPOT), ("fx_stress_position_gbp", -0.1 * POSITION)):
        expect.close(found[key], want, tol=1.0, what=f'FINDINGS["{key}"]')


@check("The report's sections", concept="deriv.hedge_cost",
       feedback="Write report.md from your code with '#' headings named Exposures, Hedges, Stresses, Costs, Recommendation and "
       "Limitations, each with at least 30 words.")
def sections(s):
    s.report(SECTIONS, min_words=30)


@check("The report states the figures as computed", concept="deriv.hedge_cost",
       feedback="State each figure the brief lists from the value your code computed, in whole units with thousands "
       "separators and a minus sign for a loss (an f-string such as f'GBP {value:,.0f}'), and the put's cost per year as a "
       "percentage with two decimals.")
def figures(s):
    s.report(SECTIONS, min_words=30)
    vp30 = N * (V(S * 0.7, VP, VC) - V(S, VP, VC)) * X
    s.expect_figures_reported({"the position's value": POSITION, "its 30% stress": vp30, "the further put's cost": N * NEW_PUT,
                               "the surplus": SURPLUS, "the 2033 gilt face": -100 * (DL - DB) / G19, "the income locked": LOCKED,
                               "the carry": LOCKED - AT_SPOT, "the euro stress on the position": -0.1 * POSITION}, rel=1e-6)
    s.expect_figures_reported({"the further put's cost per year": NEW_PUT / S / T27})


@check("Hidden check", hidden=True, category="numerical", concept="deriv.fx_forwards",
       feedback="Hidden forwards price other currency pairs and dates, including dollars per pound and rand per dollar a few "
       "years out: each currency's own curve, day count and coupon frequency, and the base currency on the top of the ratio.")
def hidden_pairs(s):
    for bc, qc, spot, dates in (("GBP", "USD", 1.230671, ["2027-03-31", "2029-10-30"]), ("USD", "ZAR", 17.5294, ["2027-04-30", "2031-10-30"])):
        got = s.call("forward_rates", spot, quotes(SETTLE, bc), bc, quotes(SETTLE, qc), qc, SETTLE, dates)
        expect.seq_close(list(got), ref_forwards(spot, quotes(SETTLE, bc), bc, quotes(SETTLE, qc), qc, SETTLE, dates), tol=1e-8,
                         what=f"forward_rates(a hidden {bc}/{qc} pair, ...)")


@check("Hidden check", hidden=True, category="correctness", concept="deriv.hedge_cost",
       feedback="The findings must be your code's figures for the family's own file: the four payments and their own dates, "
       "not a single forward for the whole year or an amount typed in.")
def hidden_consistency(s):
    found = s.findings(FIELDS)
    got = s.call("forward_rates", X, QE, "EUR", QG, "GBP", SETTLE, [x["date"] for x in INCOME])
    expect.close(found["income_locked_gbp"], sum(x["amount"] * f for x, f in zip(INCOME, got)), tol=0.01,
                 what='FINDINGS["income_locked_gbp"] against your own forward_rates')


@check("FINDINGS: the euro stresses", concept="fin.fx_hedging_intro",
       feedback="A 10% fall in the euro against sterling costs a tenth of the income at today's rate if it is not hedged, and a "
       "tenth of the share position's sterling value from part 1, which no forward on the salary covers.")
def stresses(s):
    found = s.findings(FIELDS)
    expect.close(found["fx_stress_income_unhedged_gbp"], -0.1 * AT_SPOT, tol=1.0, what='FINDINGS["fx_stress_income_unhedged_gbp"]')
    expect.close(found["fx_stress_position_gbp"], -0.1 * POSITION, tol=2.0, what='FINDINGS["fx_stress_position_gbp"]')
