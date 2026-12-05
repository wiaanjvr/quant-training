import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

CURVES = pd.read_csv("yield_curves.csv")
SETTLE = "2026-10-30"
TEN = ["3M", "6M", "1Y", "2Y", "5Y", "10Y", "30Y"]
TREASURY = {"currency": "USD", "coupon": 0.03875, "frequency": 2, "maturity": "2034-04-15"}


def quotes_of(currency, day=SETTLE):
    q = CURVES[(CURVES.currency == currency) & (CURVES.date == day)]
    return {t: float(y) for t, y in zip(q.tenor, q["yield"])}


def ref_curve(q, currency):
    """C7.3's curve, written independently: (times, log discount factors) with 0 prepended."""
    f = 1 if currency == "EUR" else 2
    basis = 360 if currency in ("USD", "EUR") else 365
    known = {0.25: 1 / (1 + q["3M"] * 0.25 * 365 / basis), 0.5: 1 / (1 + q["6M"] * 0.5 * 365 / basis)}
    grid = [k / f for k in range(1, 30 * f + 1)]
    pars = [q[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")]
    running = 0.0
    for T in grid:
        if T >= 1:
            c = np.interp(T, [1, 2, 5, 10, 30], pars) / f
            known[T] = (1 - c * running) / (1 + c)
        running += known[T]
    ts = np.array([0.0] + sorted(known))
    return ts, np.log(np.array([1.0] + [known[t] for t in ts[1:]]))


def ref_df(curve, t):
    ts, ls = curve
    t = np.asarray(t, float)
    fwd = (ls[-2] - ls[-1]) / (ts[-1] - ts[-2])
    return np.exp(np.where(t <= ts[-1], np.interp(t, ts, ls), ls[-1] - fwd * (t - ts[-1])))


def ref_flows(bond, settle):
    f, step, s = bond["frequency"], pd.DateOffset(months=12 // bond["frequency"]), pd.Timestamp(settle)
    dates = [pd.Timestamp(bond["maturity"])]
    while dates[0] - step > s:
        dates.insert(0, dates[0] - step)
    w = (dates[0] - s).days / (dates[0] - (dates[0] - step)).days
    cf = np.full(len(dates), 100 * bond["coupon"] / f)
    cf[-1] += 100
    return (w + np.arange(len(dates))) / f, cf


def ref_price(bond, q, settle, spread=0.0):
    t, cf = ref_flows(bond, settle)
    return float((cf * ref_df(ref_curve(q, bond["currency"]), t) * np.exp(-spread * t)).sum())


def ref_risk(bond, quotes, settle, spread=0.0):
    q = quotes
    t, cf = ref_flows(bond, settle)
    pv = cf * ref_df(ref_curve(q, bond["currency"]), t) * np.exp(-spread * t)
    P = pv.sum()
    krd = {k: -(ref_price(bond, {**q, k: q[k] + 1e-4}, settle, spread) - ref_price(bond, {**q, k: q[k] - 1e-4}, settle, spread)) / (2 * P * 1e-4) for k in TEN}
    return {"price": P, "duration": (t * pv).sum() / P, "convexity": (t * t * pv).sum() / P, "krd": krd}


def compare_risk(got, want, label):
    expect.true(isinstance(got, dict) and all(k in got for k in ("price", "duration", "convexity", "krd")),
                f"`bond_risk({label})` should be a dict with price, duration, convexity and krd; it gave {short(got)}.")
    expect.close(got["price"], want["price"], tol=1e-8, what=f"bond_risk({label})['price']")
    expect.close(got["duration"], want["duration"], rel=1e-5, what=f"bond_risk({label})['duration']")
    expect.close(got["convexity"], want["convexity"], rel=1e-4, what=f"bond_risk({label})['convexity']")
    for k in TEN:
        expect.close(got["krd"][k], want["krd"][k], tol=1e-6, what=f"bond_risk({label})['krd']['{k}']")


BONDS = [TREASURY, {"currency": "EUR", "coupon": 0.02625, "frequency": 1, "maturity": "2028-06-15"},
         {"currency": "GBP", "coupon": 0.0375, "frequency": 2, "maturity": "2057-01-22"},
         {"currency": "ZAR", "coupon": 0.0875, "frequency": 2, "maturity": "2035-02-28"}]


@check("Prices off each currency's curve, with and without a spread", concept="fi.bond_pricing",
       feedback="Discount each payment from vh_curves.cash_flows at the curve built from the quotes for the bond's own "
       "currency, and by exp(-spread t) for a spread: the dirty price per 100.")
def prices(s):
    for bond in BONDS:
        for spread in (0.0, 0.0125):
            expect.close(s.call("bond_price", bond, quotes_of(bond["currency"]), SETTLE, spread), ref_price(bond, quotes_of(bond["currency"]), SETTLE, spread),
                         tol=1e-8, what=f"bond_price(a {bond['currency']} bond to {bond['maturity']}, quotes, '{SETTLE}', {spread})")


@check("Duration, convexity and key-rate durations", concept="fi.key_rate_duration",
       feedback="Duration and convexity are -(1/P) dP/ds and (1/P) d2P/ds2 for a parallel shift of the zero curve: sums of "
       "t x PV and t^2 x PV over the price. Each key-rate duration bumps one quote by 1 bp both ways and rebuilds the curve.")
def risk(s):
    for bond in BONDS[:3]:
        q = quotes_of(bond["currency"])
        compare_risk(s.call("bond_risk", bond, q, SETTLE, 0.004), ref_risk(bond, q, SETTLE, 0.004), f"a {bond['currency']} bond, ..., 0.004")


@check("A shock, fully and by the shortcut", concept="fi.convexity",
       feedback="Full: the price at spread + shift less the price. Estimate: P (-D shift + C shift^2 / 2) with this bond's own "
       "duration and convexity.")
def shock(s):
    q = quotes_of("USD")
    for shift in (0.01, -0.02):
        got = s.call("bond_shock", TREASURY, q, SETTLE, shift)
        r = ref_risk(TREASURY, q, SETTLE)
        expect.close(got[0], ref_price(TREASURY, q, SETTLE, shift) - r["price"], tol=1e-8, what=f"bond_shock(the 2034 Treasury, ..., {shift})[0]")
        expect.close(got[1], r["price"] * (-r["duration"] * shift + 0.5 * r["convexity"] * shift ** 2), rel=1e-4,
                     what=f"bond_shock(the 2034 Treasury, ..., {shift})[1]")


@check("Your tests pass on a correct bond_risk", category="quality", concept="se.unit_tests",
       feedback="A test should assert what is true of any correct bond_risk; if one fails on correct code, it asserts "
       "something false. Write at least three.")
def tests_pass(s):
    expect.true(len(s.tests()) >= 3, f"Write at least three test_ functions; there are {len(s.tests())}.")
    failed = [(n, m) for n, ok, m in s.run_tests({"bond_risk": ref_risk}) if not ok]
    if failed:
        expect.true(False, f"`{failed[0][0]}` fails against a correct bond_risk ({failed[0][1]}).")


def clean_fault(bond, quotes, settle, spread=0.0):
    q = quotes
    r = ref_risk(bond, q, settle, spread)
    t, cf = ref_flows(bond, settle)
    w = t[0] * bond["frequency"]
    clean = r["price"] - 100 * bond["coupon"] / bond["frequency"] * (1 - w)
    return {**r, "duration": r["duration"] * r["price"] / clean, "convexity": r["convexity"] * r["price"] / clean}


def per_bp_fault(bond, quotes, settle, spread=0.0):
    q = quotes
    r = ref_risk(bond, q, settle, spread)
    return {**r, "krd": {k: v * 1e-4 for k, v in r["krd"].items()}}


def half_convexity_fault(bond, quotes, settle, spread=0.0):
    q = quotes
    r = ref_risk(bond, q, settle, spread)
    return {**r, "convexity": r["convexity"] / 2}


@check("Your tests catch duration on the clean price", category="quality", concept="fi.modified_duration",
       feedback="Compare the duration with the slope of the dirty price your bond_price gives, divided by that dirty price.")
def catch_clean(s):
    s.expect_tests_catch("bond_risk", clean_fault, "measures duration and convexity against the clean price")


@check("Your tests catch key-rate durations per basis point", category="quality", concept="fi.key_rate_duration",
       feedback="The key-rate durations together should explain a shift of all seven quotes: compare their sum with that "
       "shift's duration, from your bond_price with every quote moved.")
def catch_units(s):
    s.expect_tests_catch("bond_risk", per_bp_fault, "reports key-rate durations per basis point")


@check("Your tests catch half the convexity", category="quality", concept="fi.convexity",
       feedback="Compare the convexity with a second difference of the dirty price over the price, with a tolerance far "
       "smaller than half of it.")
def catch_convexity(s):
    s.expect_tests_catch("bond_risk", half_convexity_fault, "reports half the convexity")


@check("Hidden check", hidden=True, category="numerical", concept="fi.bootstrapping",
       feedback="Hidden bonds include a zero-coupon bond, an annual euro bond and a bond settling on another date, each off "
       "that date's curve and with its own spread. Build everything from the arguments: nothing may be fixed to the 2034 "
       "Treasury, to USD or to 30 October 2026.")
def hidden_bonds(s):
    cases = [({"currency": "EUR", "coupon": 0.0, "frequency": 1, "maturity": "2031-03-15"}, "2025-03-31", 0.0),
             ({"currency": "GBP", "coupon": 0.06, "frequency": 2, "maturity": "2029-12-07"}, "2024-06-28", 0.021),
             ({"currency": "ZAR", "coupon": 0.105, "frequency": 2, "maturity": "2040-01-31"}, "2026-10-30", -0.002)]
    for bond, day, spread in cases:
        q = quotes_of(bond["currency"], day)
        compare_risk(s.call("bond_risk", bond, q, day, spread), ref_risk(bond, q, day, spread), f"a hidden {bond['currency']} bond")


@check("Hidden check", hidden=True, category="numerical", concept="fi.convexity",
       feedback="On hidden shocks as large as four points either way, the full revaluation is the price at the shifted spread, "
       "and the estimate uses the bond's own duration and convexity at the starting spread.")
def hidden_shocks(s):
    bond = {"currency": "GBP", "coupon": 0.015, "frequency": 2, "maturity": "2046-07-22"}
    q = quotes_of("GBP")
    r = ref_risk(bond, q, SETTLE, 0.003)
    for shift in (0.04, -0.03):
        got = s.call("bond_shock", bond, q, SETTLE, shift, 0.003)
        expect.close(got[0], ref_price(bond, q, SETTLE, 0.003 + shift) - r["price"], tol=1e-8, what="bond_shock(a hidden gilt)[0]")
        expect.close(got[1], r["price"] * (-r["duration"] * shift + 0.5 * r["convexity"] * shift ** 2), rel=1e-4, what="bond_shock(a hidden gilt)[1]")
