import math

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from qcheck import check, expect

SETTLE = "2026-10-30"
BONDS = pd.read_csv("bonds.csv")
TERMS = {r.bond_id: r for r in BONDS.itertuples()}
SHOCK = pd.read_csv("rate_shock_market.csv").set_index("date")
M2 = SHOCK.loc["2024-11-06", "yield_usd_2y"] - SHOCK.loc["2024-08-07", "yield_usd_2y"]
M10 = SHOCK.loc["2024-11-06", "yield_usd_10y"] - SHOCK.loc["2024-08-07", "yield_usd_10y"]
FIELDS = {"face_2029": "number", "face_2056": "number", "shock_unhedged": "number", "shock_hedged_2029": "number",
          "shock_hedged_2056": "number", "parallel_hedged_2029": "number", "put_cost": "number", "loss_unhedged_25": "number",
          "loss_hedged_25": "number", "breakeven_fall": "number", "explanation": "text"}


def flows(bond_id):
    """Periods w + k, payments per 100 and accrued interest, by pandas date offsets (independent of the player's engine)."""
    b = TERMS[bond_id]
    f, settle, step = b.coupons_per_year, pd.Timestamp(SETTLE), pd.DateOffset(months=12 // b.coupons_per_year)
    dates = [pd.Timestamp(b.maturity_date)]
    while dates[0] - step > settle:
        dates.insert(0, dates[0] - step)
    w = (dates[0] - settle).days / (dates[0] - (dates[0] - step)).days
    cfs = np.full(len(dates), 100 * b.coupon_rate / f)
    cfs[-1] += 100
    return w + np.arange(len(dates)), cfs, 100 * b.coupon_rate / f * (1 - w), f


def state(bond_id):
    periods, cfs, acc, f = flows(bond_id)
    dirty = TERMS[bond_id].clean_price + acc
    px = lambda y: float((cfs / (1 + y / f) ** periods).sum())  # noqa: E731
    y = brentq(lambda y: px(y) - dirty, -0.9 * f, 3.0, xtol=1e-15)
    return periods / f, px, y, dirty


def dv01(bond_id):
    _, px, y, _ = state(bond_id)
    return -(px(y + 1e-6) - px(y - 1e-6)) / 2e-6 * 1e-4


def ref_shock(holdings, m2, m10):
    total = 0.0
    for b, face in holdings.items():
        t, px, y, dirty = state(b)
        move = m2 + float(np.clip((t[-1] - 2) / 8, 0, 1)) * (m10 - m2)
        total += face / 100 * (px(y + move) - dirty)
    return total


@check("The face that cancels the position's DV01", concept="deriv.duration_hedging",
       feedback="DV01 per 100 = modified duration x dirty price x 0.0001 at each bond's own yield. The hedge face is the "
       "position's face times the ratio of the position's DV01 per 100 to the hedge's.")
def faces(s):
    for hedge in ("VHB033", "VHB038", "VHB036"):
        expect.close(s.call("hedge_face", 8_000_000, "VHB035", hedge, BONDS, SETTLE), 8_000_000 * dv01("VHB035") / dv01(hedge),
                     rel=1e-6, what=f"hedge_face(8000000, 'VHB035', '{hedge}', bonds, '2026-10-30')")


@check("Full revaluation under a move that depends on maturity", concept="fi.modified_duration",
       feedback="Time to the last payment is (w + k) / f; the move is the 2Y change up to 2 years, the 10Y change from 10 "
       "years, linear between. Reprice each bond's payments at its own yield plus its move, and multiply by face / 100, "
       "negative for a bond sold.")
def revaluation(s):
    holdings = {"VHB035": 8_000_000.0, "VHB038": -3_000_000.0, "VHB033": 1_500_000.0}
    expect.close(s.call("shock_change", holdings, BONDS, SETTLE, M2, M10), ref_shock(holdings, M2, M10), tol=0.5, rel=1e-6,
                 what="shock_change(three USD bonds, bonds, '2026-10-30', the rate-shock moves)")


@check("FINDINGS: the bond hedges", concept="deriv.duration_hedging",
       feedback="The rate-shock moves are the 6 November 2024 less the 7 August 2024 values of yield_usd_2y and yield_usd_10y. "
       "Each hedged figure revalues the position and the sold hedge together.")
def bond_findings(s):
    found = s.findings(FIELDS)
    f29, f56 = 8_000_000 * dv01("VHB035") / dv01("VHB033"), 8_000_000 * dv01("VHB035") / dv01("VHB038")
    expect.close(found["face_2029"], f29, rel=1e-6, what='FINDINGS["face_2029"]')
    expect.close(found["face_2056"], f56, rel=1e-6, what='FINDINGS["face_2056"]')
    pos = {"VHB035": 8_000_000.0}
    expect.close(found["shock_unhedged"], ref_shock(pos, M2, M10), tol=1.0, what='FINDINGS["shock_unhedged"]')
    expect.close(found["shock_hedged_2029"], ref_shock({**pos, "VHB033": -f29}, M2, M10), tol=5.0, what='FINDINGS["shock_hedged_2029"]')
    expect.close(found["shock_hedged_2056"], ref_shock({**pos, "VHB038": -f56}, M2, M10), tol=5.0, what='FINDINGS["shock_hedged_2056"]')
    expect.close(found["parallel_hedged_2029"], ref_shock({**pos, "VHB033": -f29}, 0.01, 0.01), tol=5.0, what='FINDINGS["parallel_hedged_2029"]')


@check("FINDINGS: the equity protection", concept="deriv.hedge_cost",
       feedback="Units held = 12,000,000 / 1,139.57, one put each at 68.37. In a 25% fall the equity loses a quarter, the put "
       "pays units x (1,026 - 0.75 x 1,139.57), and the premium is spent; the put pays for itself below 1,026 - 68.37.")
def equity_findings(s):
    found = s.findings(FIELDS)
    units = 12_000_000 / 1139.57
    end = 0.75 * 1139.57
    expect.close(found["put_cost"], units * 68.37, kind="money", tol=0.01, what='FINDINGS["put_cost"]')
    expect.close(found["loss_unhedged_25"], -3_000_000.0, tol=0.01, what='FINDINGS["loss_unhedged_25"]')
    expect.close(found["loss_hedged_25"], units * (end - 1139.57 + (1026 - end) - 68.37), tol=0.01, what='FINDINGS["loss_hedged_25"]')
    expect.close(found["breakeven_fall"], 1 - (1026 - 68.37) / 1139.57, tol=1e-9, what='FINDINGS["breakeven_fall"]')


@check("Hidden check", hidden=True, category="numerical", concept="fi.modified_duration",
       feedback="On hidden holdings, in other currencies and with steepening as well as flattening moves, the revaluation must "
       "apply each bond's own move by its time to its last payment, at its own yield and coupon frequency (annual for EUR).")
def hidden_moves(s):
    for holdings, m2, m10 in (({"VHB001": 2_000_000.0, "VHB008": -1_000_000.0}, -0.005, 0.012),
                              ({"VHB017": 600_000.0, "VHB022": 400_000.0, "VHB023": -250_000.0}, 0.02, -0.004),
                              ({"VHB049": 5_000_000.0}, 0.03, 0.03)):
        expect.close(s.call("shock_change", holdings, BONDS, SETTLE, m2, m10), ref_shock(holdings, m2, m10), tol=0.5,
                     what="shock_change(hidden holdings, ...)")


@check("Hidden check", hidden=True, category="edge", concept="deriv.duration_hedging",
       feedback="Hidden hedges pair other positions and hedge bonds, including a bond hedged with itself, whose face must be "
       "the position's face, and a hedge in another currency's bond, which is still sized by DV01 per 100.")
def hidden_faces(s):
    expect.close(s.call("hedge_face", 1_000_000, "VHB022", "VHB022", BONDS, SETTLE), 1_000_000, rel=1e-9, what="hedge_face(a bond against itself)")
    for pos, hed in (("VHB022", "VHB017"), ("VHB001", "VHB008")):
        expect.close(s.call("hedge_face", 2_500_000, pos, hed, BONDS, SETTLE), 2_500_000 * dv01(pos) / dv01(hed), rel=1e-6,
                     what="hedge_face(hidden position, hidden hedge, ...)")


@check("A hedge in the bond itself leaves nothing", category="edge", concept="deriv.duration_hedging",
       feedback="Selling the same face of the same bond cancels it exactly, under any move: the change in value is zero.")
def self_hedge(s):
    got = s.call("shock_change", {"VHB035": 8_000_000.0, "VHB038": 0.0}, BONDS, SETTLE, 0.01, -0.02)
    alone = s.call("shock_change", {"VHB035": 8_000_000.0}, BONDS, SETTLE, 0.01, -0.02)
    expect.close(got, alone, tol=1e-6, what="shock_change(with a zero holding added, ...)")
    expect.close(s.call("shock_change", {"VHB035": 5_000_000.0}, BONDS, SETTLE, 0.0, 0.0), 0.0, tol=1e-6, what="shock_change(..., 0.0, 0.0)")
