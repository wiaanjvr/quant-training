import math

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from qcheck import check, expect, short

SETTLE = "2026-10-30"
CURVES = pd.read_csv("yield_curves.csv")
BONDS = pd.read_csv("bonds.csv").set_index("bond_id")
FREQ = {"USD": 2, "GBP": 2, "ZAR": 2, "EUR": 1}
BASIS = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}


def quotes(currency):
    rows = CURVES[(CURVES["currency"] == currency) & (CURVES["date"] == SETTLE)]
    return {t: float(y) for t, y in zip(rows["tenor"], rows["yield"])}


def ref_curve(currency):
    q, f, basis = quotes(currency), FREQ[currency], BASIS[currency]
    out = {0.25: 1 / (1 + q["3M"] * 0.25 * 365 / basis), 0.5: 1 / (1 + q["6M"] * 0.5 * 365 / basis)}
    coupons = [] if f == 1 else [out[0.5]]
    for k in range(f, 30 * f + 1):
        c = float(np.interp(k / f, [1, 2, 5, 10, 30], [q[n] for n in ("1Y", "2Y", "5Y", "10Y", "30Y")])) / f
        out[k / f] = (1 - c * math.fsum(coupons)) / (1 + c)
        coupons.append(out[k / f])
    ts = np.array([0.0] + sorted(out))
    lg = np.array([0.0] + [math.log(out[u]) for u in sorted(out)])
    return lambda t: np.exp(np.interp(t, ts, lg))


def bond(bond_id):
    r = BONDS.loc[bond_id]
    f, settle, step = int(r.coupons_per_year), pd.Timestamp(SETTLE), pd.DateOffset(months=12 // int(r.coupons_per_year))
    dates = [pd.Timestamp(r.maturity_date)]
    while dates[0] - step > settle:
        dates.insert(0, dates[0] - step)
    w = (dates[0] - settle).days / (dates[0] - (dates[0] - step)).days
    cf = np.full(len(dates), 100 * r.coupon_rate / f)
    cf[-1] += 100
    return (w + np.arange(len(dates))) / f, cf, r.clean_price + 100 * r.coupon_rate / f * (1 - w), r.currency


def player_curve(s, currency):
    got = s.call("bootstrap_curve", quotes(currency), currency)
    expect.true(isinstance(got, pd.DataFrame), f"`bootstrap_curve(quotes, '{currency}')` from C7.3 should return a DataFrame; it returned {short(got)}.")
    return got


def ref_risky(t, cf, disc, lam, rec):
    d, surv = disc(t), np.exp(-lam * t)
    before = np.concatenate([[1.0], surv[:-1]])
    return float((cf * d * surv).sum() + (rec * 100 * d * (before - surv)).sum())


@check("Fenland Electric's Z-spread over the dollar curve", concept="fi.credit_spread",
       feedback="Discount each payment on the government curve and by exp(-s t) as well, and find the s at which the total is "
       "the dirty price: a root-finding problem, as a yield was in C7.1.")
def fenland(s):
    t, cf, dirty, cur = bond("VHB043")
    disc = ref_curve(cur)
    ref = brentq(lambda z: float((cf * disc(t) * np.exp(-z * t)).sum()) - dirty, -0.5, 1, xtol=1e-15)
    got = s.call("z_spread", dirty, t, cf, player_curve(s, cur))
    expect.close(got, ref, kind="rate", tol=1e-9, what="z_spread(dirty, times, flows, usd_curve) for VHB043")


@check("A bond priced on the curve has no spread; one priced above has a negative one", category="edge",
       concept="fi.credit_spread",
       feedback="If the dirty price equals the payments discounted on the government curve, the spread is zero; a higher price "
       "needs a negative spread. Your search must allow both.")
def zero_and_negative(s):
    t, cf, _, _ = bond("VHB046")
    disc = ref_curve("USD")
    on_curve = float((cf * disc(t)).sum())
    curve = player_curve(s, "USD")
    expect.close(s.call("z_spread", on_curve, t, cf, curve), 0.0, tol=1e-9, what="z_spread(the curve price, ...)")
    expect.true(s.call("z_spread", on_curve + 2.0, t, cf, curve) < 0, "`z_spread` for a price 2 above the curve price should be negative.")


@check("Spread duration agrees with the price's sensitivity to the spread", category="numerical", concept="fi.spread_duration",
       feedback="Spread duration is -(1/P) dP/ds with the curve fixed: the present-value-weighted average time of the payments, "
       "each discounted on the curve and by exp(-s t).")
def sdur(s):
    t, cf, dirty, cur = bond("VHB026")
    disc = ref_curve(cur)
    price = lambda z: float((cf * disc(t) * np.exp(-z * t)).sum())
    z = 0.0185
    ref = -(price(z + 1e-6) - price(z - 1e-6)) / 2e-6 / price(z)
    expect.close(s.call("spread_duration", t, cf, player_curve(s, cur), z), ref, rel=1e-7, what="spread_duration(VHB026's payments, gbp_curve, 0.0185)")


@check("The credit triangle and default probabilities", concept="fi.default_probability",
       feedback="hazard = spread / (1 - recovery). The probability of default within T years at a constant hazard is "
       "1 - exp(-hazard T): survival compounds; it is not hazard times T.")
def triangle(s):
    s.expect_call("hazard_from_spread", 0.03, returns=0.05, tol=1e-12)
    s.expect_call("hazard_from_spread", 0.03, 0.2, returns=0.0375, tol=1e-12)
    s.expect_call("default_probability", 0.05, 5, returns=1 - math.exp(-0.25), tol=1e-12)
    s.expect_call("default_probability", 0.02, 0.5, returns=1 - math.exp(-0.01), tol=1e-12)


@check("risky_price: expected payments discounted on the curve", concept="prob.expectation",
       feedback="Each payment counts only if the issuer survives to its date, S(t) = exp(-hazard t); a default between two "
       "payment dates pays recovery x 100 at the later one, with probability S(previous) - S(this), and S = 1 before the "
       "first payment. Discount everything on the government curve.")
def risky(s):
    t, cf, _, cur = bond("VHB043")
    disc, curve = ref_curve(cur), player_curve(s, cur)
    for lam, rec in ((0.05, 0.4), (0.12, 0.25), (0.02, 0.0)):
        expect.close(s.call("risky_price", t, cf, curve, lam, rec), ref_risky(t, cf, disc, lam, rec), tol=1e-9,
                     what=f"risky_price(VHB043's payments, usd_curve, {lam}, {rec})")


@check("No hazard means the government price; more hazard or less recovery means less", category="edge",
       concept="prob.conditional",
       feedback="With hazard 0 every payment is certain, so the price is the payments discounted on the curve. Raising the "
       "hazard or lowering the recovery can only lower the expected payments.")
def limits(s):
    t, cf, _, cur = bond("VHB011")
    disc, curve = ref_curve(cur), player_curve(s, cur)
    expect.close(s.call("risky_price", t, cf, curve, 0.0), float((cf * disc(t)).sum()), tol=1e-9, what="risky_price(VHB011's payments, eur_curve, 0.0)")
    a, b, c = (s.call("risky_price", t, cf, curve, lam, rec) for lam, rec in ((0.02, 0.4), (0.04, 0.4), (0.04, 0.2)))
    expect.true(a > b > c, f"risky_price should fall as the hazard rises and as recovery falls; it gave {a:.4f}, {b:.4f}, {c:.4f}.")


@check("Spread, hazard and probability for a euro bond", concept="fi.credit_spread",
       feedback="An annual-coupon bond on the annual euro curve uses exactly the same machinery: its own payment times, the "
       "euro government factors, and the same root-finding for the spread.")
def euro(s):
    t, cf, dirty, cur = bond("VHB015")
    disc = ref_curve(cur)
    ref = brentq(lambda z: float((cf * disc(t) * np.exp(-z * t)).sum()) - dirty, -0.5, 1, xtol=1e-15)
    z = s.call("z_spread", dirty, t, cf, player_curve(s, cur))
    expect.close(z, ref, kind="rate", tol=1e-9, what="z_spread(...) for VHB015")
    expect.close(s.call("default_probability", s.call("hazard_from_spread", z), 5), 1 - math.exp(-5 * ref / 0.6), tol=1e-8,
                 what="default_probability(hazard_from_spread(VHB015's spread), 5)")
