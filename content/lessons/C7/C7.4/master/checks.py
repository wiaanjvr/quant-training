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
HISTORICAL = {"A": 0.0005, "BBB": 0.002, "BB": 0.008, "B": 0.033}


def quotes(currency, day=SETTLE):
    rows = CURVES[(CURVES["currency"] == currency) & (CURVES["date"] == day)]
    return {t: float(y) for t, y in zip(rows["tenor"], rows["yield"])}


def ref_disc(currency, day=SETTLE):
    q, f, basis = quotes(currency, day), FREQ[currency], BASIS[currency]
    out = {0.25: 1 / (1 + q["3M"] * 0.25 * 365 / basis), 0.5: 1 / (1 + q["6M"] * 0.5 * 365 / basis)}
    coupons = [] if f == 1 else [out[0.5]]
    for k in range(f, 30 * f + 1):
        c = float(np.interp(k / f, [1, 2, 5, 10, 30], [q[n] for n in ("1Y", "2Y", "5Y", "10Y", "30Y")])) / f
        out[k / f] = (1 - c * math.fsum(coupons)) / (1 + c)
        coupons.append(out[k / f])
    ts = np.array([0.0] + sorted(out))
    lg = np.array([0.0] + [math.log(out[u]) for u in sorted(out)])
    return lambda t: np.exp(np.interp(t, ts, lg))


def payments(coupon_rate, f, maturity):
    settle, step = pd.Timestamp(SETTLE), pd.DateOffset(months=12 // f)
    dates = [pd.Timestamp(maturity)]
    while dates[0] - step > settle:
        dates.insert(0, dates[0] - step)
    w = (dates[0] - settle).days / (dates[0] - (dates[0] - step)).days
    cf = np.full(len(dates), 100 * coupon_rate / f)
    cf[-1] += 100
    return (w + np.arange(len(dates))) / f, cf, 100 * coupon_rate / f * (1 - w)


def risky(t, cf, disc, lam, rec):
    d, surv = disc(t), np.exp(-lam * t)
    before = np.concatenate([[1.0], surv[:-1]])
    return float((cf * d * surv).sum() + (rec * 100 * d * (before - surv)).sum())


def solve(price, t, cf, disc, rec):
    return brentq(lambda l: risky(t, cf, disc, l, rec) - price, 0.0, 10.0, xtol=1e-15)


def curve(s, currency, day=SETTLE):
    got = s.call("bootstrap_curve", quotes(currency, day), currency)
    expect.true(isinstance(got, pd.DataFrame), f"`bootstrap_curve(quotes, '{currency}')` should return a DataFrame; it returned {short(got)}.")
    return got


def call(s, price, t, cf, cv, rec, label):
    got = s.call("implied_hazard", price, t, cf, cv, rec)
    expect.true(isinstance(got, (int, float, np.floating)) and not isinstance(got, bool),
                f"`implied_hazard({label})` should return a hazard rate as a number; it returned {short(got)}.")
    return float(got)


FIELDS = {"z_spread_bp": "number", "triangle_hazard": "number", "exact_hazard": "number", "pd_to_maturity": "number",
          "expected_loss_bp": "number", "premium_bp": "number",
          "spread_pays_mostly_for": ("expected default losses", "risk and liquidity premia"), "explanation": "text"}

T43, CF43, ACC43 = payments(0.06125, 2, "2033-07-01")
DIRTY43 = 95.352 + ACC43
DISC_USD = ref_disc("USD")


@check("Fenland's exact hazard rate", concept="fi.default_probability",
       feedback="Find the constant hazard at which the expected, discounted payments (survival-weighted coupons and principal, "
       "plus recovery after a default) equal the dirty price: a root of risky_price minus the price.")
def fenland(s):
    got = call(s, DIRTY43, T43, CF43, curve(s, "USD"), 0.4, "Fenland's dirty price, times, flows, usd_curve, 0.4")
    expect.close(got, solve(DIRTY43, T43, CF43, DISC_USD, 0.4), tol=1e-8, what="implied_hazard(...) for VHB043")


@check("The curve's own price implies no default; recovery changes the answer", category="edge", concept="prob.expectation",
       feedback="At the government price there is nothing to pay for, so the hazard is zero. With less recovery, each default "
       "costs more, so fewer defaults explain the same price.")
def edges(s):
    cv = curve(s, "USD")
    # a hair (1e-9) below the curve price, so that rounding in the player's own curve (about 1e-14) can never put the
    # price above their zero-hazard price and out of a search that starts at zero; the hazard is still 0 within 1e-8
    on_curve = float((CF43 * DISC_USD(T43)).sum()) - 1e-9
    expect.close(call(s, on_curve, T43, CF43, cv, 0.4, "the curve price, ..."), 0.0, tol=1e-8, what="implied_hazard(the curve price, ...)")
    high, low = (call(s, DIRTY43, T43, CF43, cv, r, f"..., recovery {r}") for r in (0.6, 0.2))
    expect.true(high > low, f"implied_hazard should be larger with 60% recovery than with 20%; it gave {high:.4f} and {low:.4f}.")


@check("FINDINGS for the adviser's bond", concept="fi.credit_spread",
       feedback="z_spread_bp over the dollar curve; the triangle's hazard at 40% recovery; your exact hazard; the probability of "
       "default before the last payment at the exact hazard; expected loss as the brief's historical BB rate times (1 - 0.4), "
       "in basis points; the premium is the spread minus that. Which part of the spread is larger?")
def findings(s):
    found = s.findings(FIELDS)
    z = brentq(lambda v: float((CF43 * DISC_USD(T43) * np.exp(-v * T43)).sum()) - DIRTY43, -0.5, 1, xtol=1e-15)
    lam = solve(DIRTY43, T43, CF43, DISC_USD, 0.4)
    expect.close(found["z_spread_bp"], z * 1e4, tol=1e-4, what='FINDINGS["z_spread_bp"]')
    expect.close(found["triangle_hazard"], z / 0.6, tol=1e-8, what='FINDINGS["triangle_hazard"]')
    expect.close(found["exact_hazard"], lam, tol=1e-8, what='FINDINGS["exact_hazard"]')
    expect.close(found["pd_to_maturity"], 1 - math.exp(-lam * T43[-1]), tol=1e-7, what='FINDINGS["pd_to_maturity"]')
    expect.close(found["expected_loss_bp"], 0.008 * 0.6 * 1e4, tol=1e-6, what='FINDINGS["expected_loss_bp"]')
    expect.close(found["premium_bp"], z * 1e4 - 48.0, tol=1e-4, what='FINDINGS["premium_bp"]')
    expect.true(found["spread_pays_mostly_for"] == "risk and liquidity premia",
                'FINDINGS["spread_pays_mostly_for"]: compare the expected loss with the premium.')


@check("Hidden check", hidden=True, category="numerical", concept="fi.default_probability",
       feedback="On bonds, curves and recovery rates you have not seen, pricing at the hazard you return must give back the "
       "price you were given. A triangle estimate is close but not exact; the brief asks for the hazard that reprices.")
def round_trip(s):
    rng = np.random.default_rng(20261205)
    for currency, day in (("GBP", "2026-10-30"), ("EUR", "2025-06-30"), ("ZAR", "2024-09-30")):
        cv, disc = curve(s, currency, day), ref_disc(currency, day)
        done = 0
        while done < 2:
            years = int(rng.integers(2, 20))
            coupons = [0.07, 0.09, 0.12] if currency == "ZAR" else [0.03, 0.05, 0.07]
            t, cf, _ = payments(float(rng.choice(coupons)), FREQ[currency], f"{2026 + years}-{int(rng.choice([2, 5, 8, 11])):02d}-01")
            if float((cf * disc(t)).sum()) < 80:
                continue                     # recovery of face would exceed a deep-discount bond's value
            done += 1
            lam, rec = float(rng.uniform(0.005, 0.15)), float(rng.choice([0.25, 0.4, 0.5]))
            price = risky(t, cf, disc, lam, rec)
            expect.close(call(s, price, t, cf, cv, rec, f"a hidden {currency} bond"), lam, tol=1e-7, what=f"implied_hazard(a hidden {currency} bond)")


@check("Hidden check", hidden=True, category="edge", concept="prob.conditional",
       feedback="A hidden case prices a short bond of a nearly bankrupt issuer, with a hazard far above any spread you have "
       "seen. The search must reach high hazards without giving up.")
def distressed(s):
    t, cf, _ = payments(0.08, 2, "2028-05-01")
    disc = ref_disc("USD")
    price = risky(t, cf, disc, 1.2, 0.3)
    expect.close(call(s, price, t, cf, curve(s, "USD"), 0.3, "a distressed bond"), 1.2, tol=1e-6, what="implied_hazard(a distressed bond)")


@check("A euro issuer on the euro curve", concept="fi.credit_spread",
       feedback="Use the payments, curve and recovery you are given; the same search works for an annual-coupon euro bond "
       "and a B-rated issuer.")
def euro(s):
    t, cf, acc = payments(0.08, 1, "2034-03-01")
    price = 100.669 + acc
    got = call(s, price, t, cf, curve(s, "EUR"), 0.4, "Sable Therapeutics' dirty price, ..., eur_curve, 0.4")
    expect.close(got, solve(price, t, cf, ref_disc("EUR"), 0.4), tol=1e-8, what="implied_hazard(...) for VHB015")


@check("The arrays you are given are not changed", category="quality", concept="fi.default_probability",
       feedback="Compute from the times and flows without modifying them in place: the caller reuses them.")
def no_mutation(s):
    s.expect_no_mutation("implied_hazard", DIRTY43, T43.copy(), CF43.copy(), curve(s, "USD"), 0.4)
