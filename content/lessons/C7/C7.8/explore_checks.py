import math

from scipy.stats import norm

from qcheck import check, expect


def bs(kind, S, K, T, r, v):
    d1 = (math.log(S / K) + (r + v * v / 2) * T) / (v * math.sqrt(T))
    d2 = d1 - v * math.sqrt(T)
    return S * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2) if kind == "call" else K * math.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)


def V(S):
    T, r, v = 650 / 365, 0.025388, 0.4549
    return S + bs("put", S, 32, T, r, v) - bs("call", S, 50, T, r, v)


@check("h set to 1e-7")
def e1(s):
    expect.close(s.var("h"), 1e-7, tol=1e-15, what="h")


@check("crash_full computed")
def e2(s):
    expect.close(s.var("crash_full"), V(46.14 * 0.7) - V(46.14), tol=0.001, what="crash_full")


@check("vega_per_point computed")
def e3(s):
    S, T, r, v = 46.14, 650 / 365, 0.025388, 0.4549
    vega = lambda K: S * norm.pdf((math.log(S / K) + (r + v * v / 2) * T) / (v * math.sqrt(T))) * math.sqrt(T)
    expect.close(s.var("vega_per_point"), (vega(32) - vega(50)) * 0.01 * 1_500_000, tol=50, what="vega_per_point")


@check("bump_seed_down changed")
def e4(s):
    expect.true(s.var("bump_seed_down") == 2 and s.var("bump_seed_up") == 1, "Set bump_seed_down = 2 and keep bump_seed_up = 1.")
