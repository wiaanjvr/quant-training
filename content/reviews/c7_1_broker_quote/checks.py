import numpy as np
import pandas as pd

from qcheck import check, expect


def dirty(y, c, f, maturity, settle):
    step, settle_ts = pd.DateOffset(months=12 // f), pd.Timestamp(settle)
    dates = [pd.Timestamp(maturity)]
    while dates[0] - step > settle_ts:
        dates.insert(0, dates[0] - step)
    prev = dates[0] - step
    w = (dates[0] - settle_ts).days / (dates[0] - prev).days
    flows = [100 * c / f] * len(dates)
    flows[-1] += 100
    return sum(cf / (1 + y / f) ** (w + k) for k, cf in enumerate(flows)), 100 * c / f * (1 - w)


def reprices(s, clean, c, f, maturity, settle):
    y = s.call("quoted_yield", clean, c, f, maturity, settle)
    price, accrued = dirty(float(y), c, f, maturity, settle)
    expect.close(price - accrued, clean, tol=1e-7, what=f"the clean price at quoted_yield({clean}, {c}, {f}, '{maturity}', '{settle}')")
    return float(y)


@check("A par bond on a coupon date yields its coupon", concept="fi.ytm",
       feedback="On a coupon date with the price at 100, the yield that reproduces it is the coupon rate.")
def par(s):
    s.expect_call("quoted_yield", 100.0, 0.05, 2, "2031-06-01", "2026-12-01", returns=0.05, tol=1e-8)


@check("Naledi's euro corporate", concept="fi.ytm",
       feedback="Solve for the yield at which the dirty price (payments discounted by (1 + y/f) ** -(w + k)) equals the "
       "clean price plus ACT/ACT accrued interest.")
def naledi(s):
    reprices(s, 96.40, 0.0425, 1, "2038-12-01", "2026-12-09")


@check("A negative yield and a distressed price", category="edge", concept="fi.ytm",
       feedback="A price above the sum of the remaining payments has a negative yield, and a deeply discounted one a yield "
       "far above the coupon. Search on a bracket that allows both.")
def extremes(s):
    expect.true(reprices(s, 102.0, 0.0, 1, "2028-06-15", "2026-12-09") < 0, "A zero-coupon bond priced at 102 should have a negative yield.")
    expect.true(reprices(s, 45.0, 0.07, 2, "2031-03-01", "2026-12-09") > 0.25, "A 7% bond priced at 45 should yield far more than 25%.")
