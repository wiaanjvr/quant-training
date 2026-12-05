import math

from scipy.stats import norm

from qcheck import check, expect


def ref(S, K, T, r, v):
    F = S * math.exp(r * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    return math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))


@check("The trust's options", concept="deriv.black_scholes",
       feedback="S N(d1) - K e^{-rT} N(d2) with d1 = (ln(S/K) + (r + vol^2/2) T) / (vol sqrt T) and d2 = d1 - vol sqrt T.")
def trust(s):
    s.expect_call("call_value", 114.59, 100.0, 1.5, 0.0347, 0.30, returns=ref(114.59, 100.0, 1.5, 0.0347, 0.30), tol=1e-9)


@check("Other inputs", concept="deriv.black_scholes",
       feedback="The discount factor e^{-rT} applies to the strike only; vol sqrt T is the standard deviation of ln S_T.")
def others(s):
    for case in ((38.07, 48.0, 2.0, 0.025, 0.486), (50.0, 50.0, 0.25, 0.0, 0.2)):
        s.expect_call("call_value", *case, returns=ref(*case), tol=1e-9)


@check("With almost no volatility, an in-the-money call is a certain payment", category="edge", concept="deriv.black_scholes",
       feedback="As vol shrinks, the call is worth S - K e^{-rT} when that is positive: the payoff becomes certain.")
def certain(s):
    s.expect_call("call_value", 120.0, 100.0, 1.0, 0.04, 1e-6, returns=120.0 - 100 * math.exp(-0.04), tol=1e-6)
