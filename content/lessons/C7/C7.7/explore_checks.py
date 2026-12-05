import math

from scipy.stats import norm

from qcheck import check, expect


@check("steps set to 1000")
def e1(s):
    expect.true(s.var("steps") == 1000, "Set steps = 1000 and run again.")


@check("paths set to 400,000")
def e2(s):
    expect.true(s.var("paths") == 400_000, "Set paths = 400_000 and run again.")


@check("spread_value at 40% volatility")
def e3(s):
    expect.true(abs(s.var("vol") - 0.40) < 1e-12, "Set vol = 0.40 first.")
    expect.close(s.var("spread_value"), 6.0020 - 4.3835, tol=0.002, what="spread_value")


@check("prob_below_floor computed")
def e4(s):
    T, r, v = 731 / 365, 0.025135, 0.4860
    d2 = (math.log(38.07 / 32) + (r - v * v / 2) * T) / (v * math.sqrt(T))
    expect.close(s.var("prob_below_floor"), norm.cdf(-d2), tol=0.002, what="prob_below_floor")
