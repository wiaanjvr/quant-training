import math

from qcheck import check, expect


@check("The Haddads' one-year rate, one year forward", concept="fi.spot_forward_rates",
       feedback="Discount factors exp(-z t) must chain: exp(-z2 t2) = exp(-z1 t1) x exp(-f (t2 - t1)). Solve for f.")
def haddad(s):
    s.expect_call("implied_forward", 0.034, 1, 0.0354, 2, returns=(0.0354 * 2 - 0.034) / 1, tol=1e-12)


@check("A flat curve, and a forward over several years", category="edge", concept="fi.spot_forward_rates",
       feedback="When the zero rates are equal the forward equals them; the formula divides by the length of the forward "
       "period, t2 - t1, not by t2.")
def flat(s):
    s.expect_call("implied_forward", 0.04, 2, 0.04, 5, returns=0.04, tol=1e-12)
    s.expect_call("implied_forward", 0.03, 5, 0.035, 10, returns=(0.035 * 10 - 0.03 * 5) / 5, tol=1e-12)


@check("Continuous to annual compounding", concept="fi.spot_forward_rates",
       feedback="A rate r compounded continuously grows 1 to exp(r) in a year, so the annual rate is exp(r) - 1.")
def annual(s):
    s.expect_call("annual_equivalent", 0.04, returns=math.exp(0.04) - 1, tol=1e-12)
