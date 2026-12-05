import math

from scipy.stats import norm

from qcheck import check, expect


def put(S, K, T, r, v):
    d1 = (math.log(S / K) + (r + v * v / 2) * T) / (v * math.sqrt(T))
    return K * math.exp(-r * T) * norm.cdf(-(d1 - v * math.sqrt(T))) - S * norm.cdf(-d1)


@check("put_at_last_year_vol computed")
def e1(s):
    expect.close(s.var("put_at_last_year_vol"), put(1139.57, 1026.0, 364 / 365, 0.033952, 0.218962) / 1139.57, tol=2e-4,
                 what="put_at_last_year_vol")


@check("a price above its bound refused")
def e2(s):
    expect.true(s.error is not None and s.error.get("type") == "ValueError",
                "Call implied_vol with a call price of 1200.0 for the 1140 strike and run it, so that it raises.")


@check("skew_2026 computed")
def e3(s):
    expect.close(s.var("skew_2026"), 0.30551 - 0.23297, tol=5e-4, what="skew_2026")


@check("window set to 63")
def e4(s):
    expect.true(s.var("window") == 63, "Set window = 63 and run again.")
