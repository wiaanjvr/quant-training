import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

SETTLE = "2026-10-30"
CURVES = pd.read_csv("yield_curves.csv")
BONDS = pd.read_csv("bonds.csv")
TERMS = {r.bond_id: r for r in BONDS.itertuples()}
FREQ = {"USD": 2, "GBP": 2, "ZAR": 2, "EUR": 1}
BASIS = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}
PAR = [("1Y", 1), ("2Y", 2), ("5Y", 5), ("10Y", 10), ("30Y", 30)]
TENORS = ["3M", "6M", "1Y", "2Y", "5Y", "10Y", "30Y"]
BULLET, BARBELL = {"VHB035": 2_000_000}, {"VHB033": 1_430_000, "VHB038": 555_000}
STEEPENER = {"1Y": -0.0040, "2Y": -0.0040, "5Y": -0.0020, "30Y": 0.0060}


def quotes(currency, day=SETTLE):
    rows = CURVES[(CURVES["currency"] == currency) & (CURVES["date"] == day)]
    return {t: float(y) for t, y in zip(rows["tenor"], rows["yield"])}


def factors(q, currency):
    f, basis = FREQ[currency], BASIS[currency]
    out = {0.25: 1 / (1 + q["3M"] * 0.25 * 365 / basis), 0.5: 1 / (1 + q["6M"] * 0.5 * 365 / basis)}
    coupons = [] if f == 1 else [out[0.5]]
    for k in range(f, 30 * f + 1):
        c = float(np.interp(k / f, [p for _, p in PAR], [q[n] for n, _ in PAR])) / f
        out[k / f] = (1 - c * math.fsum(coupons)) / (1 + c)
        coupons.append(out[k / f])
    ts = np.array([0.0] + sorted(out))
    lg = np.array([0.0] + [math.log(out[u]) for u in sorted(out)])
    last = (lg[-2] - lg[-1]) / (ts[-1] - ts[-2])
    return lambda t: np.exp(np.where(t <= ts[-1], np.interp(t, ts, lg), lg[-1] - last * (t - ts[-1])))


def flows(coupon_rate, f, maturity, settle=SETTLE):
    settle_ts, step = pd.Timestamp(settle), pd.DateOffset(months=12 // f)
    dates = [pd.Timestamp(maturity)]
    while dates[0] - step > settle_ts:
        dates.insert(0, dates[0] - step)
    w = (dates[0] - settle_ts).days / (dates[0] - (dates[0] - step)).days
    cf = np.full(len(dates), 100 * coupon_rate / f)
    cf[-1] += 100
    return (w + np.arange(len(dates))) / f, cf


def price(q, currency, coupon_rate, f, maturity):
    t, cf = flows(coupon_rate, f, maturity)
    return float((cf * factors(q, currency)(t)).sum())


def ref_krd(coupon_rate, f, maturity, q, currency):
    p = price(q, currency, coupon_rate, f, maturity)
    out = {}
    for k in q:
        up, dn = dict(q), dict(q)
        up[k] += 1e-4
        dn[k] -= 1e-4
        out[k] = -(price(up, currency, coupon_rate, f, maturity) - price(dn, currency, coupon_rate, f, maturity)) / (2e-4 * p)
    return out


def value(holdings, q, currency):
    return sum(face / 100 * price(q, currency, TERMS[b].coupon_rate, TERMS[b].coupons_per_year, TERMS[b].maturity_date)
               for b, face in holdings.items())


def krds(s, bond_id, q, currency):
    r = TERMS[bond_id] if isinstance(bond_id, str) else bond_id
    got = s.call("key_rate_durations", r.coupon_rate, int(r.coupons_per_year), r.maturity_date, SETTLE, q, currency)
    expect.true(isinstance(got, dict) and set(got) == set(TENORS),
                f"`key_rate_durations(...)` should return a dict with one entry per quote ({', '.join(TENORS)}); it returned {short(got)}.")
    return got


FIELDS = {"bullet_duration": "number", "barbell_duration": "number", "bullet_krd_30y": "number", "barbell_krd_30y": "number",
          "bullet_steepener": "number", "barbell_steepener": "number", "since_march_gap": "number", "explanation": "text"}


@check("Key-rate durations of a long Treasury", concept="fi.key_rate_duration",
       feedback="For each of the seven quotes: bump it up and down by one basis point, rebuild the whole curve, reprice the bond "
       "off each, and take -(P_up - P_down) / (2 x P x 0.0001), with P the price off today's curve.")
def long_bond(s):
    q = quotes("USD")
    got = krds(s, "VHB038", q, "USD")
    ref = ref_krd(0.04125, 2, "2056-07-15", q, "USD")
    for k in sorted(TENORS, key=lambda name: -abs(ref[name])):
        expect.close(got[k], ref[k], tol=1e-6, rel=1e-6, what=f"key_rate_durations(VHB038's terms, ...)['{k}']")


@check("A bond's exposure stays near its own maturity", category="edge", concept="fi.key_rate_duration",
       feedback="Because the par curve joins the quotes with straight lines, a bump at one quote fades to nothing at its "
       "neighbours. A bond maturing in about 2.4 years cannot be exposed to the 10Y or 30Y quotes.")
def local(s):
    got = krds(s, "VHB033", quotes("USD"), "USD")
    expect.true(abs(got["10Y"]) < 1e-6 and abs(got["30Y"]) < 1e-6,
                f"VHB033 (maturing 2029) shows exposure at 10Y ({got['10Y']:.4f}) or 30Y ({got['30Y']:.4f}).")
    expect.true(got["2Y"] > 1.5, f"VHB033's 2Y key-rate duration should carry most of its duration, but it is {got['2Y']:.3f}.")


@check("Tobias's steepener on the two portfolios", concept="fi.key_rate_duration",
       feedback="Move each named quote by its shift (the others stay put), rebuild the curve, reprice the holdings off both "
       "curves, and return the proportional change in their value.")
def steepener(s):
    q = quotes("USD")
    for name, holdings in (("bullet", BULLET), ("barbell", BARBELL)):
        got = s.call("portfolio_change", holdings, BONDS, SETTLE, q, "USD", STEEPENER)
        moved = {k: v + STEEPENER.get(k, 0.0) for k, v in q.items()}
        expect.close(got, value(holdings, moved, "USD") / value(holdings, q, "USD") - 1, tol=1e-10,
                     what=f"portfolio_change({name}, bonds, '2026-10-30', usd_quotes, 'USD', steepener)")


@check("FINDINGS for the bullet and the barbell", concept="fi.key_rate_duration",
       feedback="Each portfolio's duration is the sum of its value-weighted key-rate durations; its 30Y figure is the 30Y entry. "
       "The steepener figures come from portfolio_change. The gap since March is the barbell's change minus the bullet's, "
       "each repriced off the 31 March 2026 and 30 October 2026 dollar curves at today's settlement.")
def findings(s):
    found = s.findings(FIELDS)
    q, march = quotes("USD"), quotes("USD", "2026-03-31")
    ref = {}
    for name, holdings in (("bullet", BULLET), ("barbell", BARBELL)):
        total = value(holdings, q, "USD")
        k = {t: 0.0 for t in TENORS}
        for b, face in holdings.items():
            r = TERMS[b]
            v = face / 100 * price(q, "USD", r.coupon_rate, 2, r.maturity_date)
            for t, d in ref_krd(r.coupon_rate, 2, r.maturity_date, q, "USD").items():
                k[t] += v * d / total
        moved = {t: y + STEEPENER.get(t, 0.0) for t, y in q.items()}
        ref[name] = (sum(k.values()), k["30Y"], value(holdings, moved, "USD") / total - 1, total / value(holdings, march, "USD") - 1)
    for name in ("bullet", "barbell"):
        expect.close(found[f"{name}_duration"], ref[name][0], tol=1e-5, what=f'FINDINGS["{name}_duration"]')
        expect.close(found[f"{name}_krd_30y"], ref[name][1], tol=1e-5, what=f'FINDINGS["{name}_krd_30y"]')
        expect.close(found[f"{name}_steepener"], ref[name][2], tol=1e-8, what=f'FINDINGS["{name}_steepener"]')
    expect.close(found["since_march_gap"], ref["barbell"][3] - ref["bullet"][3], tol=1e-8, what='FINDINGS["since_march_gap"]')


@check("Hidden check", hidden=True, category="numerical", concept="fi.key_rate_duration",
       feedback="On bonds and curves you have not seen, your key-rate durations must add up to the bond's sensitivity to a "
       "one basis point move of every quote together, and each must match a rebuild of the curve with only that quote bumped.")
def sums(s):
    rng = np.random.default_rng(20261204)
    for currency, day in (("GBP", "2025-06-30"), ("EUR", "2024-09-30"), ("ZAR", "2026-10-30")):
        q = quotes(currency, day)
        for _ in range(2):
            years = int(rng.integers(2, 29))
            maturity = f"{2026 + years}-{int(rng.choice([3, 6, 9, 12])):02d}-15"
            bond = pd.Series({"coupon_rate": float(rng.choice([0.0, 0.02, 0.045, 0.09])), "coupons_per_year": FREQ[currency],
                              "maturity_date": maturity})
            got = krds(s, bond, q, currency)
            ref = ref_krd(bond.coupon_rate, FREQ[currency], maturity, q, currency)
            up = {k: v + 1e-4 for k, v in q.items()}
            dn = {k: v - 1e-4 for k, v in q.items()}
            p = price(q, currency, bond.coupon_rate, FREQ[currency], maturity)
            parallel = -(price(up, currency, bond.coupon_rate, FREQ[currency], maturity) - price(dn, currency, bond.coupon_rate, FREQ[currency], maturity)) / (2e-4 * p)
            expect.close(sum(got.values()), parallel, rel=1e-4, what=f"the sum of the key-rate durations of a hidden {currency} bond")
            for k in TENORS:
                expect.close(got[k], ref[k], tol=1e-6, rel=1e-6, what=f"a hidden {currency} bond's {k} key-rate duration")


@check("Hidden check", hidden=True, category="edge", concept="fi.curve_shapes",
       feedback="A hidden scenario twists a euro curve, raising some quotes and lowering others and leaving the rest untouched, "
       "on holdings you have not seen. Only the named quotes move; the curve is rebuilt from all seven.")
def twist(s):
    q = quotes("EUR")
    holdings = {"VHB002": 600_000, "VHB005": 400_000, "VHB011": 300_000}
    shifts = {"3M": 0.0015, "2Y": 0.0005, "10Y": -0.0010, "30Y": -0.0020}
    moved = {k: v + shifts.get(k, 0.0) for k, v in q.items()}
    got = s.call("portfolio_change", holdings, BONDS, SETTLE, q, "EUR", shifts)
    expect.close(got, value(holdings, moved, "EUR") / value(holdings, q, "EUR") - 1, tol=1e-10, what="portfolio_change(hidden euro twist)")


@check("No shift, no change; the inputs are not changed", category="edge", concept="fi.bootstrapping",
       feedback="With no shifts the curve is rebuilt from the same quotes, so the change is zero. Copy the quotes before "
       "bumping them: the caller's dict must come back as it went in.")
def unchanged(s):
    q = quotes("GBP")
    got = s.call("portfolio_change", {"VHB019": 500_000}, BONDS, SETTLE, q, "GBP", {})
    expect.close(got, 0.0, tol=1e-12, what="portfolio_change(..., shifts={})")
    r = TERMS["VHB019"]
    s.expect_no_mutation("key_rate_durations", r.coupon_rate, 2, r.maturity_date, SETTLE, dict(q), "GBP")
    s.expect_no_mutation("portfolio_change", {"VHB019": 500_000}, BONDS.copy(), SETTLE, dict(q), "GBP", {"10Y": 0.001})
