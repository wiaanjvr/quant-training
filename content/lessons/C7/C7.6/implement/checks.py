import math

import numpy as np
from scipy.stats import norm

from qcheck import check, expect, short

PRICES = np.array([0.0, 12.5, 31.99, 32.0, 32.01, 40.0, 48.0, 75.0])


def bs(kind, S, K, T, r, vol, q=0.0):
    d1 = (math.log(S / K) + (r - q + vol * vol / 2) * T) / (vol * math.sqrt(T))
    d2 = d1 - vol * math.sqrt(T)
    if kind == "call":
        return S * math.exp(-q * T) * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)
    return K * math.exp(-r * T) * norm.cdf(-d2) - S * math.exp(-q * T) * norm.cdf(-d1)


def as_array(value, what):
    try:
        out = np.asarray(value, dtype=float)
    except (TypeError, ValueError):
        expect.true(False, f"`{what}` should be numbers, but it gave {short(value)}.")
    return out


@check("Calls and puts at expiry, on one price and on an array", concept="deriv.option_payoffs",
       feedback="A call pays max(S - K, 0) and a put max(K - S, 0). Use np.maximum, which works element by element on an "
       "array; Python's max does not.")
def payoffs(s):
    s.expect_call("payoff", "call", 55.0, 48.0, returns=7.0)
    s.expect_call("payoff", "put", 55.0, 48.0, returns=0.0)
    got = as_array(s.call("payoff", "put", PRICES, 32.0), "payoff('put', prices, 32.0)")
    expect.true(got.shape == PRICES.shape, f"`payoff('put', prices, 32.0)` should give one value per price ({PRICES.size}); it gave shape {got.shape}.")
    expect.seq_close(got, list(np.maximum(32.0 - PRICES, 0.0)), tol=1e-12, what="payoff('put', prices, 32.0)")
    got = as_array(s.call("payoff", "call", PRICES, 32.0), "payoff('call', prices, 32.0)")
    expect.seq_close(got, list(np.maximum(PRICES - 32.0, 0.0)), tol=1e-12, what="payoff('call', prices, 32.0)")


@check("An unknown kind is refused", category="edge", concept="deriv.option_payoffs",
       feedback="Only 'call' and 'put' are options. Anything else, a typo such as 'Call' or a 'forward', should raise "
       "ValueError rather than return a number nobody asked for.")
def unknown(s):
    for kind in ("Call", "forward"):
        expect.raises(ValueError, s.fn("payoff"), kind, 40.0, 32.0, what=f"payoff({kind!r}, 40.0, 32.0)")


@check("The collar stays between its strikes", concept="deriv.option_strategies",
       feedback="A share, a long put at 32 and a short call at 48: below 32 the put makes up the loss, above 48 the short "
       "call takes the gain. Add each leg's payoff times its quantity, with a share paying the price itself.")
def collar(s):
    legs = [{"kind": "share", "strike": None, "quantity": 1}, {"kind": "put", "strike": 32.0, "quantity": 1},
            {"kind": "call", "strike": 48.0, "quantity": -1}]
    got = as_array(s.call("position_value", legs, PRICES), "position_value(collar, prices)")
    expect.seq_close(got, list(np.clip(PRICES, 32.0, 48.0)), tol=1e-12, what="position_value(collar, prices)")
    expect.close(s.call("position_value", legs, 60.0), 48.0, tol=1e-12, what="position_value(collar, 60.0)")


@check("Quantities scale and short legs count against", concept="deriv.option_strategies",
       feedback="Each leg contributes quantity x payoff. A quantity of -3 is three options sold: their payoff is owed, so "
       "it counts negatively.")
def quantities(s):
    legs = [{"kind": "put", "strike": 100.0, "quantity": 2.5}, {"kind": "put", "strike": 80.0, "quantity": -3},
            {"kind": "call", "strike": 120.0, "quantity": -1}]
    want = 2.5 * np.maximum(100 - PRICES * 3, 0) - 3 * np.maximum(80 - PRICES * 3, 0) - np.maximum(PRICES * 3 - 120, 0)
    got = as_array(s.call("position_value", legs, PRICES * 3), "position_value(legs, prices)")
    expect.seq_close(got, list(want), tol=1e-9, what="position_value(a put spread with a short call, prices)")


@check("Profit is value less premiums paid, plus premiums received", concept="deriv.option_strategies",
       feedback="Subtract quantity x premium for every leg: a long leg's premium was paid, a short leg's (negative "
       "quantity) was received and so adds back. A share's premium is the price paid for it.")
def profit(s):
    legs = [{"kind": "share", "strike": None, "quantity": 1, "premium": 38.07},
            {"kind": "put", "strike": 32.0, "quantity": 1, "premium": 6.68},
            {"kind": "call", "strike": 48.0, "quantity": -1, "premium": 7.37}]
    want = np.clip(PRICES, 32.0, 48.0) - 38.07 - 6.68 + 7.37
    got = as_array(s.call("position_profit", legs, PRICES), "position_profit(collar, prices)")
    expect.seq_close(got, list(want), tol=1e-9, what="position_profit(collar with premiums, prices)")


@check("Black-Scholes prices satisfy parity", concept="deriv.put_call_parity",
       feedback="C - P must equal S e^{-qT} - K e^{-rT}: a long call and a short put pay S_T - K at expiry, like a forward. "
       "Discount the strike at the rate and the spot at the income yield, both continuously compounded.")
def parity(s):
    for S, K, T, r, vol, q in ((38.07, 32.0, 731 / 365, 0.025135, 0.486, 0.0), (1139.57, 1026.0, 0.99726, 0.033952, 0.24, 0.0),
                               (100.0, 120.0, 0.5, 0.05, 0.3, 0.02)):
        C, P = bs("call", S, K, T, r, vol, q), bs("put", S, K, T, r, vol, q)
        expect.close(s.call("parity_gap", C, P, S, K, r, T, income=q), 0.0, tol=1e-9, what=f"parity_gap(C, P, {S}, {K}, {r}, {T:.4f}, income={q})")
    gap = s.call("parity_gap", 13.57, 6.68, 38.07, 32.0, 0.025135, 731 / 365)
    expect.close(gap, 13.57 - 6.68 - (38.07 - 32 * math.exp(-0.025135 * 731 / 365)), tol=1e-9,
                 what="parity_gap(13.57, 6.68, 38.07, 32.0, 0.025135, 731 / 365)")


@check("The forward a call and a put imply", concept="deriv.put_call_parity",
       feedback="Parity in forward form: C - P = e^{-rT} (F - K), so F = K + (C - P) e^{rT}. On Black-Scholes prices it is "
       "the cost-of-carry forward S e^{(r - q)T} of C7.5.")
def forward(s):
    for S, K, T, r, vol, q in ((38.07, 44.0, 731 / 365, 0.025135, 0.5, 0.01), (50.0, 50.0, 1.5, 0.04, 0.2, 0.0)):
        C, P = bs("call", S, K, T, r, vol, q), bs("put", S, K, T, r, vol, q)
        expect.close(s.call("implied_forward", C, P, K, r, T), S * math.exp((r - q) * T), rel=1e-10,
                     what=f"implied_forward(C, P, {K}, {r}, {T:.4f})")


@check("The legs are not changed", category="edge", concept="deriv.option_strategies",
       feedback="Read the legs; never modify the dicts or the list you are given, for example by popping keys or "
       "replacing a share's strike.")
def untouched(s):
    legs = [{"kind": "share", "strike": None, "quantity": 1, "premium": 38.07},
            {"kind": "put", "strike": 32.0, "quantity": 1, "premium": 6.68}]
    s.expect_no_mutation("position_profit", legs, PRICES.copy())
    s.expect_no_mutation("position_value", legs, PRICES.copy())
