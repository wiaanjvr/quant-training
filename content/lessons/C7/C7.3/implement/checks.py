import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

CURVES = pd.read_csv("yield_curves.csv")
FREQ = {"USD": 2, "GBP": 2, "ZAR": 2, "EUR": 1}
BASIS = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}
PAR = {"1Y": 1, "2Y": 2, "5Y": 5, "10Y": 10, "30Y": 30}


def quotes(currency, day="2026-10-30"):
    rows = CURVES[(CURVES["currency"] == currency) & (CURVES["date"] == day)]
    return {t: float(y) for t, y in zip(rows["tenor"], rows["yield"])}


def reference(q, currency):
    """Discount factors by solving each par bond for its last factor, in a different order of operations."""
    f, basis = FREQ[currency], BASIS[currency]
    known = [(0.25, 1 / (1 + q["3M"] * 0.25 * 365 / basis)), (0.5, 1 / (1 + q["6M"] * 0.5 * 365 / basis))]
    coupon_dfs = [] if f == 1 else [known[1][1]]
    pts, ys = list(PAR.values()), [q[k] for k in PAR]
    for k in range(f, 30 * f + 1):
        t = k / f
        c = np.interp(t, pts, ys) / f
        df = (1 - c * math.fsum(coupon_dfs)) / (1 + c)
        coupon_dfs.append(df)
        known.append((t, df))
    return dict(known)


def ref_discount(dfs, t):
    ts = np.array([0.0] + sorted(dfs))
    lg = np.array([0.0] + [math.log(dfs[u]) for u in sorted(dfs)])
    if t <= ts[-1]:
        return math.exp(np.interp(t, ts, lg))
    return math.exp(lg[-1] - (lg[-2] - lg[-1]) / (ts[-1] - ts[-2]) * (t - ts[-1]))


def curve(s, currency, day="2026-10-30"):
    q = quotes(currency, day)
    got = s.call("bootstrap_curve", q, currency)
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == ["t", "discount_factor", "zero_rate"],
                f"`bootstrap_curve(quotes, '{currency}')` should return a DataFrame with the columns t, discount_factor, "
                f"zero_rate; it returned {short(got)}.")
    return got, q


@check("The dollar curve: every discount factor and zero rate", concept="fi.bootstrapping",
       feedback="3M and 6M: 1 / (1 + y tau) with tau = t x 365 / 360 for USD. Then, for each coupon date from 1 year to 30, "
       "the par yield interpolated linearly in maturity, and P(T) = (1 - c/f x sum of earlier coupon-date factors) / (1 + c/f). "
       "Zero rates are -ln P / t.")
def dollar(s):
    got, q = curve(s, "USD")
    ref = reference(q, "USD")
    expect.seq_close(got["t"].to_numpy(), sorted(ref), tol=1e-12, what="bootstrap_curve(usd_quotes, 'USD')['t']")
    expect.seq_close(got["discount_factor"].to_numpy(), [ref[t] for t in sorted(ref)], tol=1e-12,
                     what="bootstrap_curve(usd_quotes, 'USD')['discount_factor']")
    expect.seq_close(got["zero_rate"].to_numpy(), [-math.log(ref[t]) / t for t in sorted(ref)], tol=1e-12,
                     what="bootstrap_curve(usd_quotes, 'USD')['zero_rate']")


@check("Sterling on ACT/365 and the euro curve's annual grid", category="edge", concept="fin.money_market_instruments",
       feedback="Sterling and rand money-market points use 365 days; dollar and euro 360. Euro par bonds pay once a year, so the "
       "euro grid is 0.25, 0.5 and then every whole year to 30: 32 points, and the 6M factor is not a coupon date.")
def other_currencies(s):
    for currency in ("GBP", "EUR"):
        got, q = curve(s, currency)
        ref = reference(q, currency)
        expect.true(len(got) == len(ref), f"`bootstrap_curve(quotes, '{currency}')` should have {len(ref)} rows, but it has {len(got)}.")
        expect.seq_close(got["discount_factor"].to_numpy(), [ref[t] for t in sorted(ref)], tol=1e-12,
                         what=f"bootstrap_curve(quotes, '{currency}')['discount_factor']")


@check("Every par bond at a quote prices back to par", category="numerical", concept="fi.bootstrapping",
       feedback="Build the curve so that a bond paying the quoted par yield on the coupon grid is worth exactly 100 at every "
       "quoted maturity: that is what a par yield means.")
def par_bonds(s):
    got, q = curve(s, "ZAR")
    dfs = dict(zip(got["t"], got["discount_factor"]))
    for tenor, years in PAR.items():
        c = q[tenor] / 2
        value = 100 * c * sum(dfs[k / 2] for k in range(1, 2 * years + 1)) + 100 * dfs[float(years)]
        expect.close(value, 100.0, tol=1e-9, what=f"a {tenor} rand par bond priced on your curve")


@check("discount_factor between, at and beyond the grid", concept="fi.spot_forward_rates",
       feedback="Interpolate log discount factors linearly in time, with P(0) = 1; past the last point, extend the last "
       "segment's forward rate. Accept an array of times and return an array.")
def interpolation(s):
    got, q = curve(s, "USD")
    ref = reference(q, "USD")
    ts = np.array([0.1, 0.25, 0.7, 3.3, 17.25, 30.0, 30.46])
    out = s.call("discount_factor", got, ts)
    expect.true(isinstance(out, np.ndarray) and out.shape == ts.shape,
                f"`discount_factor(curve, an array of 7 times)` should return an array of 7 factors; it returned {short(out)}.")
    expect.seq_close(out, [ref_discount(ref, t) for t in ts], tol=1e-12, what="discount_factor(curve, times)")
    expect.close(s.call("discount_factor", got, 4.6), ref_discount(ref, 4.6), tol=1e-12, what="discount_factor(curve, 4.6)")


@check("Forward rates", concept="fi.spot_forward_rates",
       feedback="f(t1, t2) = ln(P(t1) / P(t2)) / (t2 - t1), continuously compounded, from your interpolated factors.")
def forwards(s):
    got, q = curve(s, "USD")
    ref = reference(q, "USD")
    for t1, t2 in ((1, 2), (5, 10), (9.5, 10), (10, 10.5), (0.3, 0.8)):
        want = math.log(ref_discount(ref, t1) / ref_discount(ref, t2)) / (t2 - t1)
        expect.close(s.call("forward_rate", got, t1, t2), want, tol=1e-12, what=f"forward_rate(usd_curve, {t1}, {t2})")


@check("A forward from today is the zero rate", category="edge", concept="calc.exp_log",
       feedback="With t1 = 0, P(0) = 1, so the forward from 0 to t is -ln P(t) / t: the zero rate.")
def from_today(s):
    got, _ = curve(s, "GBP")
    row = got.iloc[10]
    expect.close(s.call("forward_rate", got, 0.0, float(row["t"])), float(row["zero_rate"]), tol=1e-12,
                 what=f"forward_rate(gbp_curve, 0.0, {row['t']})")


@check("A Treasury priced off the curve", concept="fi.bond_pricing",
       feedback="Take the bond's payments and times from C7.1's cash_flows ((w + k) / f years) and discount each at the "
       "curve's factor for its time: a dirty price per 100.")
def bond(s):
    got, q = curve(s, "USD")
    ref = reference(q, "USD")
    settle, step = pd.Timestamp("2026-10-30"), pd.DateOffset(months=6)
    dates = [pd.Timestamp("2034-04-15")]
    while dates[0] - step > settle:
        dates.insert(0, dates[0] - step)
    w = (dates[0] - settle).days / (dates[0] - (dates[0] - step)).days
    flows = [100 * 0.03875 / 2] * len(dates)
    flows[-1] += 100
    want = sum(cf * ref_discount(ref, (w + k) / 2) for k, cf in enumerate(flows))
    expect.close(s.call("curve_price", got, 0.03875, 2, "2034-04-15", "2026-10-30"), want, tol=1e-10,
                 what="curve_price(usd_curve, 0.03875, 2, '2034-04-15', '2026-10-30')")
