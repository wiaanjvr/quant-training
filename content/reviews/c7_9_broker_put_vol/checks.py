import math

from scipy.optimize import brentq
from scipy.stats import norm

from qcheck import check, expect


def price(kind, S, K, T, r, v):
    F = S * math.exp(r * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    c = math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    return c if kind == "call" else c - math.exp(-r * T) * (F - K)


@check("The broker's put", concept="deriv.implied_vol",
       feedback="Find the volatility at which Black-Scholes gives the quoted price: pricing at your answer must give 6.10 back.")
def broker(s):
    v = s.call("implied_vol", 6.10, "put", 132.57, 120.0, 1.0, 0.033953)
    expect.close(price("put", 132.57, 120.0, 1.0, 0.033953, float(v)), 6.10, tol=1e-8, what="the price at implied_vol(6.10, 'put', ...)")


@check("Calls too, far from the money", concept="deriv.implied_vol",
       feedback="Solve with the kind you are given; a call's price uses the call formula.")
def calls(s):
    p = price("call", 132.57, 160.0, 0.5, 0.03, 0.31)
    expect.close(s.call("implied_vol", p, "call", 132.57, 160.0, 0.5, 0.03), 0.31, tol=1e-7, what="implied_vol(<a call priced at 0.31>, ...)")


@check("Impossible prices are refused", category="edge", concept="deriv.implied_vol",
       feedback="A put can never be worth more than its strike discounted, nor a call more than the share: raise ValueError.")
def refuse(s):
    expect.raises(ValueError, s.fn("implied_vol"), 130.0, "put", 132.57, 120.0, 1.0, 0.033953, what="implied_vol(130.0, 'put', ...)")
    expect.raises(ValueError, s.fn("implied_vol"), 140.0, "call", 132.57, 120.0, 1.0, 0.033953, what="implied_vol(140.0, 'call', ...)")
