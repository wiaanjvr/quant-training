import numpy as np
import pandas as pd
from scipy.optimize import brentq

from qcheck import check, expect, short

SETTLE = "2026-10-30"
BONDS = pd.read_csv("bonds.csv")
TERMS = {r.bond_id: r for r in BONDS.itertuples()}
KEYS = ["dirty", "macaulay", "modified", "convexity", "dv01"]


def flows(coupon_rate, f, maturity, settle):
    settle_ts, step = pd.Timestamp(settle), pd.DateOffset(months=12 // f)
    dates = [pd.Timestamp(maturity)]
    while dates[0] - step > settle_ts:
        dates.insert(0, dates[0] - step)
    previous = dates[0] - step
    w = (dates[0] - settle_ts).days / (dates[0] - previous).days
    cfs = np.full(len(dates), 100 * coupon_rate / f)
    cfs[-1] += 100
    return (w + np.arange(len(dates))) / f, cfs, 100 * coupon_rate / f * (1 - w)


def price(y, coupon_rate, f, maturity, settle):
    t, cf, _ = flows(coupon_rate, f, maturity, settle)
    return float(sum(c / (1 + y / f) ** (f * u) for u, c in zip(t, cf)))


def reference(y, coupon_rate, f, maturity, settle):
    t, cf, _ = flows(coupon_rate, f, maturity, settle)
    pv = cf / (1 + y / f) ** (f * t)
    p = pv.sum()
    mac = float((t * pv).sum() / p)
    mod = mac / (1 + y / f)
    conv = float((t * (t + 1 / f) * pv).sum() / p / (1 + y / f) ** 2)
    return {"dirty": float(p), "macaulay": mac, "modified": mod, "convexity": conv, "dv01": mod * p * 1e-4}


def own_yield(bond_id):
    r = TERMS[bond_id]
    target = r.clean_price + flows(r.coupon_rate, r.coupons_per_year, r.maturity_date, SETTLE)[2]
    return brentq(lambda y: price(y, r.coupon_rate, r.coupons_per_year, r.maturity_date, SETTLE) - target, -0.5, 3, xtol=1e-15)


def measures(s, y, args, label):
    got = s.call("risk_measures", y, *args)
    expect.true(isinstance(got, dict) and all(k in got for k in KEYS),
                f"`risk_measures({label})` should return a dict with the keys {KEYS}, but it returned {short(got)}.")
    return got


def args_of(bond_id):
    r = TERMS[bond_id]
    return (r.coupon_rate, r.coupons_per_year, r.maturity_date, SETTLE)


@check("Durations and convexity of the 1.5% gilt of 2046", concept="fi.macaulay_duration",
       feedback="Weight each payment's time t by its present value and divide by the dirty price for Macaulay duration; "
       "divide that by (1 + y/f) for modified duration. Convexity weights t (t + 1/f), divides by the price and by "
       "(1 + y/f) squared.")
def gilt(s):
    y, args = own_yield("VHB021"), args_of("VHB021")
    got, ref = measures(s, y, args, "y, 0.015, 2, '2046-08-15', '2026-10-30'"), reference(y, *args)
    for key in KEYS:
        expect.close(got[key], ref[key], kind="closed_form", what=f"risk_measures(...)['{key}']")


@check("A euro bond paying once a year", concept="fi.modified_duration",
       feedback="With f = 1 the yield compounds once a year: modified duration is Macaulay over (1 + y), and convexity "
       "uses t (t + 1).")
def annual(s):
    y, args = own_yield("VHB005"), args_of("VHB005")
    got, ref = measures(s, y, args, "y, 0.01625, 1, '2046-11-15', '2026-10-30'"), reference(y, *args)
    for key in ("modified", "convexity"):
        expect.close(got[key], ref[key], kind="closed_form", what=f"risk_measures(...)['{key}'] for VHB005")


@check("Modified duration and convexity agree with numerical derivatives", category="numerical", concept="fi.convexity",
       feedback="Modified duration is -P'(y) / P and convexity P''(y) / P. Check yours against central differences of the "
       "price: (P(y+h) - P(y-h)) / 2h and (P(y+h) - 2P(y) + P(y-h)) / h^2.")
def numerical(s):
    args = args_of("VHB046")
    y = 0.06
    got = measures(s, y, args, "0.06, 0.05625, 2, '2037-03-01', '2026-10-30'")
    p = price(y, *args)
    h1, h2 = 1e-6, 1e-4
    slope = (price(y + h1, *args) - price(y - h1, *args)) / (2 * h1)
    curve = (price(y + h2, *args) - 2 * p + price(y - h2, *args)) / h2**2
    expect.close(got["modified"], -slope / p, rel=1e-6, what="risk_measures(0.06, ...)['modified']")
    expect.close(got["convexity"], curve / p, rel=1e-5, what="risk_measures(0.06, ...)['convexity']")


@check("A zero-coupon bond's Macaulay duration is its time to maturity", category="edge", concept="fi.macaulay_duration",
       feedback="With one payment, the present-value-weighted average time is that payment's time.")
def zero(s):
    args = (0.0, 2, "2041-06-15", SETTLE)
    t, _, _ = flows(*args)
    got = measures(s, 0.045, args, "0.045, 0.0, 2, '2041-06-15', '2026-10-30'")
    expect.close(got["macaulay"], float(t[-1]), kind="closed_form", what="risk_measures(... a zero-coupon bond ...)['macaulay']")


@check("DV01 is modified duration times price times one basis point", concept="fi.modified_duration",
       feedback="DV01 per 100 = modified duration x dirty price x 0.0001: positive for a long bond, the loss for a one basis "
       "point rise.")
def dv01(s):
    args = args_of("VHB063")
    got = measures(s, 0.1017, args, "0.1017, 0.105, 2, '2032-03-01', '2026-10-30'")
    expect.close(got["dv01"], got["modified"] * got["dirty"] * 1e-4, kind="closed_form", what="risk_measures(...)['dv01']")
    bumped = price(0.1018, *args) - price(0.1017, *args)
    expect.close(got["dv01"], -bumped, rel=1e-3, what="risk_measures(...)['dv01'] against a one basis point reprice")


@check("The closed form agrees with the sum on coupon dates", concept="fi.macaulay_duration",
       feedback="Use D f = (1 + i) / i - (1 + i + n (c/f - i)) / ((c/f) ((1 + i)^n - 1) + i) with i = y/f, then divide by "
       "f for years. It must agree with the weighted sum for annual and semi-annual bonds, zero coupons and one period.")
def closed(s):
    for c, f, n, y in ((0.04, 2, 20, 0.05), (0.0325, 1, 7, 0.031), (0.0, 2, 30, 0.04), (0.08, 2, 1, 0.06), (0.06, 2, 60, 0.06)):
        t = np.arange(1, n + 1) / f
        cf = np.full(n, 100 * c / f)
        cf[-1] += 100
        pv = cf / (1 + y / f) ** (f * t)
        expect.close(s.call("macaulay_closed_form", c, f, n, y), float((t * pv).sum() / pv.sum()), kind="closed_form",
                     what=f"macaulay_closed_form({c}, {f}, {n}, {y})")


@check("First- and second-order estimates of a price change", concept="fi.duration_approximation",
       feedback="First order: -D_mod x shift. Second order adds half the convexity times the shift squared. Any other order "
       "raises ValueError.")
def estimate(s):
    s.expect_call("price_change_estimate", 7.5, 70.0, 0.01, order=1, returns=-0.075, tol=1e-12)
    s.expect_call("price_change_estimate", 7.5, 70.0, 0.01, returns=-0.0715, tol=1e-12)
    s.expect_call("price_change_estimate", 16.0, 300.0, -0.02, returns=0.32 + 0.06, tol=1e-12)
    expect.raises(ValueError, s.fn("price_change_estimate"), 7.5, 70.0, 0.01, order=3, what="price_change_estimate(..., order=3)")


@check("risk_table: every bond on the list", concept="fi.modified_duration",
       feedback="Solve each bond's yield from its clean price (C7.1), then compute the measures at that yield. One row per "
       "bond, indexed by bond_id in file order, with the columns ytm, macaulay, modified, convexity and dv01. Do not change "
       "the table you are given.")
def table(s):
    got = s.call("risk_table", BONDS, SETTLE)
    cols = ["ytm", "macaulay", "modified", "convexity", "dv01"]
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == cols and list(got.index) == list(BONDS["bond_id"]),
                f"`risk_table(bonds, '2026-10-30')` should be a DataFrame indexed by bond_id in file order with columns {cols}; "
                f"it returned {short(got)}.")
    for bond_id in BONDS["bond_id"]:
        y = own_yield(bond_id)
        ref = reference(y, *args_of(bond_id))
        expect.close(got.loc[bond_id, "ytm"], y, kind="rate", what=f"risk_table(...).loc['{bond_id}', 'ytm']")
        for key in cols[1:]:
            expect.close(got.loc[bond_id, key], ref[key], rel=1e-6, what=f"risk_table(...).loc['{bond_id}', '{key}']")
    s.expect_no_mutation("risk_table", BONDS.copy(), SETTLE)
