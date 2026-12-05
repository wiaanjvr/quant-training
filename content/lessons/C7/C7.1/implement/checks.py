import numpy as np
import pandas as pd
from scipy.optimize import brentq

from qcheck import check, expect, short

SETTLE = "2026-10-30"
BONDS = pd.read_csv("bonds.csv")
_TERMS = {r.bond_id: (r.coupon_rate, r.coupons_per_year, r.maturity_date) for r in BONDS.itertuples()}


def reference(coupon_rate, f, maturity, settle):
    """(times, flows, elapsed days, period days, previous coupon) from pandas date offsets."""
    settle_ts, step = pd.Timestamp(settle), pd.DateOffset(months=12 // f)
    dates = [pd.Timestamp(maturity)]
    while dates[0] - step > settle_ts:
        dates.insert(0, dates[0] - step)
    previous = dates[0] - step
    period = (dates[0] - previous).days
    w = (dates[0] - settle_ts).days / period
    times = np.array([(w + k) / f for k in range(len(dates))])
    flows = np.array([100 * coupon_rate / f] * len(dates))
    flows[-1] += 100
    return times, flows, (settle_ts - previous).days, period, previous


def ref_accrued(coupon_rate, f, maturity, settle):
    _, _, elapsed, period, _ = reference(coupon_rate, f, maturity, settle)
    return 100 * coupon_rate / f * elapsed / period


def ref_dirty(y, coupon_rate, f, maturity, settle):
    times, flows, *_ = reference(coupon_rate, f, maturity, settle)
    return sum(cf / (1 + y / f) ** (f * t) for t, cf in zip(times, flows))


def ref_yield(clean, coupon_rate, f, maturity, settle):
    target = clean + ref_accrued(coupon_rate, f, maturity, settle)
    return brentq(lambda y: ref_dirty(y, coupon_rate, f, maturity, settle) - target, -0.9 * f, 5.0, xtol=1e-15)


def terms(bond_id):
    return _TERMS[bond_id] + (SETTLE,)


@check("cash_flows: times and payments of the 3.25% gilt of 2028", concept="fi.bond_pricing",
       feedback="Step back from maturity by 12 / f months to the first coupon date after settlement. w is the days from "
       "settlement to that date over the days in its coupon period; payment k (from 0) is (w + k) / f years away. Every "
       "payment is the coupon 100c/f, and the last adds 100.")
def flows_gilt(s):
    got = s.call("cash_flows", *terms("VHB017"))
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`cash_flows(...)` should return (times, flows), but it returned {short(got)}.")
    times, flows, *_ = reference(*terms("VHB017"))
    expect.true(isinstance(got[0], np.ndarray) and isinstance(got[1], np.ndarray), "Both `times` and `flows` should be NumPy arrays.")
    expect.seq_close(got[0], list(times), tol=1e-12, what="cash_flows(0.0325, 2, '2028-11-15', '2026-10-30')[0]")
    expect.seq_close(got[1], list(flows), tol=1e-12, what="cash_flows(0.0325, 2, '2028-11-15', '2026-10-30')[1]")


@check("On a coupon date: that coupon has been paid and nothing has accrued", category="edge", concept="fi.accrued_clean_dirty",
       feedback="A coupon falling on the settlement date belongs to the seller. The next payment is then a whole period away "
       "(w = 1), and the accrued interest is zero.")
def on_coupon_date(s):
    args = (0.0325, 2, "2028-11-15", "2026-11-15")
    times, flows = s.call("cash_flows", *args)
    expect.seq_close(times, [0.5, 1.0, 1.5, 2.0], tol=1e-12, what="cash_flows(0.0325, 2, '2028-11-15', '2026-11-15')[0]")
    expect.close(s.call("accrued_interest", *args), 0.0, tol=1e-12, what="accrued_interest(0.0325, 2, '2028-11-15', '2026-11-15')")


@check("ACT/ACT accrued interest on semi-annual and annual bonds", concept="fi.accrued_clean_dirty",
       feedback="ACT/ACT: the coupon per period times the actual days since the previous coupon date over the actual days "
       "from that date to the next.")
def act_act(s):
    for bond_id in ("VHB063", "VHB029", "VHB012", "VHB005"):
        args = terms(bond_id)
        expect.close(s.call("accrued_interest", *args), ref_accrued(*args), kind="closed_form",
                     what=f"accrued_interest{args} ({bond_id})")


@check("30/360 and ACT/365 accrued interest", concept="fin.day_count",
       feedback="30/360 counts every month as 30 days (from the 1st to the 30th of the same month is 29 days) over a period "
       "of 360 / f days. ACT/365 is the annual coupon times actual days elapsed over 365.")
def other_conventions(s):
    args = terms("VHB045")
    expect.close(s.call("accrued_interest", *args, convention="30/360"), 2.4375 * 179 / 180, kind="closed_form",
                 what="accrued_interest(0.04875, 2, '2031-11-01', '2026-10-30', convention='30/360')")
    expect.close(s.call("accrued_interest", *args, convention="ACT/365"), 4.875 * 182 / 365, kind="closed_form",
                 what="accrued_interest(0.04875, 2, '2031-11-01', '2026-10-30', convention='ACT/365')")
    args = terms("VHB012")          # annual: 1 November 2025 to 30 October 2026
    expect.close(s.call("accrued_interest", *args, convention="30/360"), 4.5 * 359 / 360, kind="closed_form",
                 what="accrued_interest(0.045, 1, '2036-11-01', '2026-10-30', convention='30/360')")
    expect.raises(ValueError, s.fn("accrued_interest"), *args, convention="ACT/364",
                  what="accrued_interest(..., convention='ACT/364')")


@check("dirty_price at one yield and at an array of yields", concept="ds.numpy_vectorisation",
       feedback="Discount each payment by (1 + y/f) ** (-f t). For an array of yields, broadcast (yields as a column against "
       "the row of times) and sum each row, returning one price per yield as an array.")
def dirty(s):
    args = terms("VHB021")
    expect.close(s.call("dirty_price", 0.0366, *args), ref_dirty(0.0366, *args), kind="closed_form",
                 what="dirty_price(0.0366, 0.015, 2, '2046-08-15', '2026-10-30')")
    ys = np.array([-0.01, 0.0, 0.03, 0.08, 0.25])
    got = s.call("dirty_price", ys, *args)
    expect.true(isinstance(got, np.ndarray) and got.shape == (5,),
                f"`dirty_price(np.array([...five yields...]), ...)` should return an array of five prices, but it returned {short(got)}.")
    expect.seq_close(got, [ref_dirty(y, *args) for y in ys], tol=1e-9, what="dirty_price(five yields, ...)")


@check("clean_price is the dirty price less ACT/ACT accrued", concept="fi.accrued_clean_dirty",
       feedback="The market quotes clean: subtract the accrued interest (ACT/ACT) from the dirty price, for one yield or many.")
def clean(s):
    args = terms("VHB029")
    expect.close(s.call("clean_price", 0.080002, *args), ref_dirty(0.080002, *args) - ref_accrued(*args), kind="closed_form",
                 what="clean_price(0.080002, 0.075, 2, '2029-11-01', '2026-10-30')")
    got = s.call("clean_price", np.array([0.07, 0.09]), *args)
    expect.seq_close(got, [ref_dirty(y, *args) - ref_accrued(*args) for y in (0.07, 0.09)], tol=1e-9,
                     what="clean_price(np.array([0.07, 0.09]), ...)")


@check("newton_step follows the tangent of the dirty price", concept="fi.ytm",
       feedback="The next guess is y - (P(y) - P*) / P'(y), with P* the clean price plus accrued and "
       "P'(y) = -sum t CF (1 + y/f) ** (-f t - 1): the chain rule, with its extra factor 1 / (1 + y/f).")
def newton(s):
    args = terms("VHB021")
    clean_px = 69.751
    times, flows, *_ = reference(*args)
    target = clean_px + ref_accrued(*args)
    for y in (0.015, 0.05):
        error = ref_dirty(y, *args) - target
        slope = -sum(t * cf / (1 + y / 2) ** (2 * t + 1) for t, cf in zip(times, flows))
        expect.close(s.call("newton_step", y, clean_px, *args), y - error / slope, kind="closed_form",
                     what=f"newton_step({y}, 69.751, 0.015, 2, '2046-08-15', '2026-10-30')")


@check("yield_to_maturity: an ordinary bond, a distressed one and a negative yield", category="edge", concept="fi.ytm",
       feedback="The yield must reproduce the clean price however far it is from the coupon: well above 30% for a bond "
       "priced at 41, below zero for a zero-coupon bond priced above 100. Start Newton at the coupon and never let a "
       "step fall to -f or below, where the price is undefined.")
def ytm(s):
    cases = [(101.294,) + terms("VHB063"), (41.0,) + terms("VHB041"), (101.20, 0.0, 1, "2028-06-15", SETTLE)]
    for case in cases:
        expect.close(s.call("yield_to_maturity", *case), ref_yield(*case), kind="rate", tol=5e-9,
                     what=f"yield_to_maturity{case}")
    expect.raises(ValueError, s.fn("yield_to_maturity"), 0.0, *terms("VHB063"), what="yield_to_maturity(0.0, ...)")


@check("yield_table: every bond in the list", concept="fi.ytm",
       feedback="One row per bond, indexed by bond_id in file order, with columns accrued, dirty, ytm and annual_effective "
       "((1 + y/f) ** f - 1). Do not change the table you are given.")
def table(s):
    got = s.call("yield_table", BONDS, SETTLE)
    expect.true(isinstance(got, pd.DataFrame), f"`yield_table(bonds, '2026-10-30')` should return a DataFrame, but it returned {short(got)}.")
    expect.true(list(got.columns) == ["accrued", "dirty", "ytm", "annual_effective"],
                f"The columns should be ['accrued', 'dirty', 'ytm', 'annual_effective'], but they are {list(got.columns)}.")
    expect.true(list(got.index) == list(BONDS["bond_id"]), "The table should be indexed by bond_id, in the file's order, with all 64 bonds.")
    for r in BONDS.itertuples():
        args = terms(r.bond_id)
        y = ref_yield(r.clean_price, *args)
        row = got.loc[r.bond_id]
        expect.close(row["accrued"], ref_accrued(*args), kind="closed_form", what=f"yield_table(...).loc['{r.bond_id}', 'accrued']")
        expect.close(row["dirty"], r.clean_price + ref_accrued(*args), kind="closed_form", what=f"yield_table(...).loc['{r.bond_id}', 'dirty']")
        expect.close(row["ytm"], y, kind="rate", what=f"yield_table(...).loc['{r.bond_id}', 'ytm']")
        expect.close(row["annual_effective"], (1 + y / r.coupons_per_year) ** r.coupons_per_year - 1, kind="rate",
                     what=f"yield_table(...).loc['{r.bond_id}', 'annual_effective']")
    s.expect_no_mutation("yield_table", BONDS.copy(), SETTLE)
