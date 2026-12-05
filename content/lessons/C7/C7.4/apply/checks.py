import math

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from qcheck import check, expect, short

SETTLE = "2026-10-30"
CURVES = pd.read_csv("yield_curves.csv")
BONDS = pd.read_csv("bonds.csv")
CORP = BONDS[BONDS["kind"] != "government"]
FREQ = {"USD": 2, "GBP": 2, "ZAR": 2, "EUR": 1}
BASIS = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}
COLUMNS = ["currency", "rating", "z_spread_bp", "spread_duration", "spread_dv01", "hazard", "pd_5y"]


def ref_curve(currency, day=SETTLE):
    rows = CURVES[(CURVES["currency"] == currency) & (CURVES["date"] == day)]
    q, f, basis = dict(zip(rows["tenor"], rows["yield"])), FREQ[currency], BASIS[currency]
    out = {0.25: 1 / (1 + q["3M"] * 0.25 * 365 / basis), 0.5: 1 / (1 + q["6M"] * 0.5 * 365 / basis)}
    coupons = [] if f == 1 else [out[0.5]]
    for k in range(f, 30 * f + 1):
        c = float(np.interp(k / f, [1, 2, 5, 10, 30], [q[n] for n in ("1Y", "2Y", "5Y", "10Y", "30Y")])) / f
        out[k / f] = (1 - c * math.fsum(coupons)) / (1 + c)
        coupons.append(out[k / f])
    ts = np.array([0.0] + sorted(out))
    lg = np.array([0.0] + [math.log(out[u]) for u in sorted(out)])
    return lambda t: np.exp(np.interp(t, ts, lg))


CURVE_FNS = {c: ref_curve(c) for c in FREQ}


def ref_row(r, recovery=0.4):
    f, settle, step = r.coupons_per_year, pd.Timestamp(SETTLE), pd.DateOffset(months=12 // r.coupons_per_year)
    dates = [pd.Timestamp(r.maturity_date)]
    while dates[0] - step > settle:
        dates.insert(0, dates[0] - step)
    w = (dates[0] - settle).days / (dates[0] - (dates[0] - step)).days
    t = (w + np.arange(len(dates))) / f
    cf = np.full(len(dates), 100 * r.coupon_rate / f)
    cf[-1] += 100
    dirty = r.clean_price + 100 * r.coupon_rate / f * (1 - w)
    d = CURVE_FNS[r.currency](t) * cf
    z = brentq(lambda s: float((d * np.exp(-s * t)).sum()) - dirty, -0.5, 1, xtol=1e-15)
    pv = d * np.exp(-z * t)
    dur = float((t * pv).sum() / pv.sum())
    lam = z / (1 - recovery)
    return {"z_spread_bp": z * 1e4, "spread_duration": dur, "spread_dv01": dur * dirty * 1e-4, "hazard": lam, "pd_5y": 1 - math.exp(-5 * lam)}


REF = {r.bond_id: ref_row(r) for r in CORP.itertuples()}


def run(s, recovery=None):
    args = (BONDS, CURVES, SETTLE) if recovery is None else (BONDS, CURVES, SETTLE, recovery)
    got = s.call("credit_table", *args)
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == COLUMNS and list(got.index) == list(CORP["bond_id"]),
                f"`credit_table(bonds, curves, '2026-10-30')` should have one row per corporate bond in file order and the columns "
                f"{COLUMNS}; it returned {short(got)}.")
    return got


@check("Z-spreads of all 40 corporate bonds, each over its own government", concept="fi.credit_spread",
       feedback="Build each currency's government curve on the settlement date and measure every corporate bond against the "
       "curve of its own currency, in basis points (the spread times 10,000).")
def spreads(s):
    got = run(s)
    for bond_id, ref in REF.items():
        expect.close(got.loc[bond_id, "z_spread_bp"], ref["z_spread_bp"], tol=1e-4, what=f"credit_table(...).loc['{bond_id}', 'z_spread_bp']")


@check("Spread durations and spread DV01s", concept="fi.spread_duration",
       feedback="Spread duration is the present-value-weighted average time at the bond's own Z-spread; the spread DV01 per 100 "
       "is that times the dirty price times 0.0001.")
def durations(s):
    got = run(s)
    for bond_id, ref in REF.items():
        for key in ("spread_duration", "spread_dv01"):
            expect.close(got.loc[bond_id, key], ref[key], rel=1e-7, what=f"credit_table(...).loc['{bond_id}', '{key}']")


@check("Hazards and five-year default probabilities at 40% recovery", concept="fi.default_probability",
       feedback="hazard = spread / (1 - recovery), with the spread as a decimal; pd_5y = 1 - exp(-5 hazard).")
def hazards(s):
    got = run(s)
    for bond_id, ref in REF.items():
        for key in ("hazard", "pd_5y"):      # from a root-found spread (to 1e-9): the numerical policy, relative 1e-6
            expect.close(got.loc[bond_id, key], ref[key], rel=1e-6, what=f"credit_table(...).loc['{bond_id}', '{key}']")


@check("A different recovery assumption", category="edge", concept="fi.default_probability",
       feedback="Recovery is an argument and changes only the hazard and the probabilities: the spread is the market's.")
def recovery(s):
    got = run(s, 0.2)
    for bond_id in ("VHB043", "VHB063", "VHB016"):
        r = CORP[CORP["bond_id"] == bond_id].iloc[0]
        ref = ref_row(r, 0.2)
        expect.close(got.loc[bond_id, "hazard"], ref["hazard"], rel=1e-6, what=f"credit_table(..., 0.2).loc['{bond_id}', 'hazard']")
        expect.close(got.loc[bond_id, "z_spread_bp"], REF[bond_id]["z_spread_bp"], tol=1e-4, what=f"credit_table(..., 0.2).loc['{bond_id}', 'z_spread_bp']")


@check("Ratings, best first", concept="fi.credit_spread",
       feedback="Group by rating in the order A, BBB, BB, B (only those present) with the columns bonds (a count), "
       "median_spread_bp and median_hazard.")
def ratings(s):
    table = pd.DataFrame(REF).T
    table.insert(0, "rating", CORP.set_index("bond_id").loc[table.index, "rating"])
    table.insert(0, "currency", CORP.set_index("bond_id").loc[table.index, "currency"])
    got = s.call("rating_summary", table[COLUMNS])
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == ["A", "BBB", "BB", "B"]
                and list(got.columns) == ["bonds", "median_spread_bp", "median_hazard"],
                f"`rating_summary(table)` should be indexed A, BBB, BB, B with columns bonds, median_spread_bp, median_hazard; it returned {short(got)}.")
    for rating in ("A", "BBB", "BB", "B"):
        sub = table[table["rating"] == rating]
        expect.equal(int(got.loc[rating, "bonds"]), len(sub), what=f"rating_summary(table).loc['{rating}', 'bonds']")
        expect.close(got.loc[rating, "median_spread_bp"], float(np.median(sub["z_spread_bp"].astype(float))), tol=1e-6,
                     what=f"rating_summary(table).loc['{rating}', 'median_spread_bp']")
        expect.close(got.loc[rating, "median_hazard"], float(np.median(sub["hazard"].astype(float))), tol=1e-9,
                     what=f"rating_summary(table).loc['{rating}', 'median_hazard']")
    partial = table[table["rating"].isin(["BB", "A"])][COLUMNS]
    expect.true(list(s.call("rating_summary", partial).index) == ["A", "BB"], "With only A and BB bonds, the summary should have the rows A and BB, in that order.")


@check("The tables you are given are not changed", category="quality", concept="fi.credit_spread",
       feedback="Filter and compute into new objects; do not add columns to `bonds` or `curves`.")
def no_mutation(s):
    s.expect_no_mutation("credit_table", BONDS.copy(), CURVES.copy(), SETTLE)


@check("Another date's curves", category="edge", concept="fi.spot_forward_rates",
       feedback="Build the government curves for the settlement date you are given, and time the payments and accrued interest "
       "from that date too; nothing in the function should assume 30 October 2026.")
def other_date(s):
    got = s.call("credit_table", BONDS, CURVES, "2026-09-30")
    r = CORP[CORP["bond_id"] == "VHB043"].iloc[0]
    old = CURVE_FNS.copy()
    CURVE_FNS.update({c: ref_curve(c, "2026-09-30") for c in FREQ})
    global SETTLE
    saved, SETTLE = SETTLE, "2026-09-30"
    try:
        ref = ref_row(r)
    finally:
        SETTLE = saved
        CURVE_FNS.update(old)
    expect.close(got.loc["VHB043", "z_spread_bp"], ref["z_spread_bp"], tol=1e-4, what="credit_table(bonds, curves, '2026-09-30').loc['VHB043', 'z_spread_bp']")
