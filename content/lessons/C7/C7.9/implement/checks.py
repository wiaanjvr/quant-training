import math

import pytest
from scipy.optimize import brentq
from scipy.stats import norm

from qcheck import check, expect


def bs_price(kind, S, K, T, r, v, q=0.0):
    F = S * math.exp((r - q) * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    c = math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    return c if kind == "call" else c - math.exp(-r * T) * (F - K)


def bounds(kind, S, K, T, r, q=0.0):
    a, b = S * math.exp(-q * T), K * math.exp(-r * T)
    return (max(a - b, 0.0), a) if kind == "call" else (max(b - a, 0.0), b)


def good(price, kind, spot, strike, years, rate, income=0.0):
    p, S, K, T, r = price, spot, strike, years, rate
    lo, hi = bounds(kind, S, K, T, r, income)
    if not lo < p < hi:
        raise ValueError("outside the bounds")
    return brentq(lambda v: bs_price(kind, S, K, T, r, v, income) - p, 1e-6, 5.0, xtol=1e-14)


def puts_as_calls(price, kind, spot, strike, years, rate, income=0.0):
    p, S, K, T, r = price, spot, strike, years, rate
    """Fault: solves every quote with the call formula."""
    lo, hi = bounds(kind, S, K, T, r, income)
    if not lo < p < hi:
        raise ValueError("outside the bounds")
    try:
        return brentq(lambda v: bs_price("call", S, K, T, r, v, income) - p, 1e-6, 5.0, xtol=1e-14)
    except ValueError:
        return 1e-6


def no_guard(price, kind, spot, strike, years, rate, income=0.0):
    p, S, K, T, r = price, spot, strike, years, rate
    """Fault: returns the edge of its search instead of refusing a price outside the bounds."""
    f = lambda v: bs_price(kind, S, K, T, r, v, income) - p  # noqa: E731
    if f(1e-6) > 0:
        return 1e-6
    if f(5.0) < 0:
        return 5.0
    return brentq(f, 1e-6, 5.0, xtol=1e-14)


def stops_early(price, kind, spot, strike, years, rate, income=0.0):
    p, S, K, T, r = price, spot, strike, years, rate
    """Fault: a bisection that stops once the bracket is about 1e-3 wide."""
    lo, hi = bounds(kind, S, K, T, r, income)
    if not lo < p < hi:
        raise ValueError("outside the bounds")
    a, b = 1e-6, 5.0
    while b - a > 2e-3:
        m = (a + b) / 2
        a, b = (m, b) if bs_price(kind, S, K, T, r, m, income) < p else (a, m)
    return (a + b) / 2


CASES = [("put", 1139.57, 1026.0, 364 / 365, 0.033952, 0.3055, 0.0), ("call", 1139.57, 1367.0, 364 / 365, 0.033952, 0.2055, 0.0),
         ("put", 38.07, 32.0, 731 / 365, 0.025135, 0.52, 0.01), ("call", 100.0, 60.0, 0.25, 0.05, 1.4, 0.0),
         ("put", 50.0, 49.0, 7 / 365, 0.02, 0.15, 0.0)]


@check("No-arbitrage bounds for calls and puts", concept="deriv.implied_vol",
       feedback="A call lies between max(S e^{-qT} - K e^{-rT}, 0) and S e^{-qT}; a put between max(K e^{-rT} - S e^{-qT}, 0) "
       "and K e^{-rT}. Return the pair (low, high).")
def bound_values(s):
    for kind, S, K, T, r, _, q in CASES:
        got = s.call("no_arbitrage_bounds", kind, S, K, T, r, income=q)
        expect.seq_close(list(got), list(bounds(kind, S, K, T, r, q)), tol=1e-10, what=f"no_arbitrage_bounds('{kind}', {S}, {K}, ...)")


@check("Implied volatility reprices the quote", concept="deriv.implied_vol",
       feedback="Find the vol at which black_scholes equals the price with a bracketing solver between 1e-6 and 5. Pricing at "
       "your answer must give the quote back to within 1e-8, for calls and puts, near and far from the money.")
def round_trip(s):
    for kind, S, K, T, r, v, q in CASES:
        p = bs_price(kind, S, K, T, r, v, q)
        got = s.call("implied_vol", p, kind, S, K, T, r, income=q)
        expect.close(bs_price(kind, S, K, T, r, float(got), q), p, tol=1e-8, what=f"the price at implied_vol(<a {kind} priced at {v}>, ...)")
    got = s.call("implied_vol", 68.37, "put", 1139.57, 1026.0, 364 / 365, 0.033952)
    expect.close(got, good(68.37, "put", 1139.57, 1026.0, 364 / 365, 0.033952), tol=1e-7, what="implied_vol(68.37, 'put', 1139.57, 1026.0, 364 / 365, 0.033952)")


@check("Prices on or outside the bounds are refused", category="edge", concept="deriv.implied_vol",
       feedback="A call above the index, a put above its discounted strike, or any price at or below the lower bound has no "
       "implied volatility. Check the bounds first and raise ValueError; do not return the edge of the bracket.")
def refuse(s):
    f = s.fn("implied_vol")
    expect.raises(ValueError, f, 1200.0, "call", 1139.57, 1140.0, 364 / 365, 0.033952, what="implied_vol(1200.0, 'call', 1139.57, 1140.0, ...)")
    expect.raises(ValueError, f, 0.0, "put", 1139.57, 855.0, 364 / 365, 0.033952, what="implied_vol(0.0, 'put', 1139.57, 855.0, ...)")
    low = bounds("call", 1139.57, 684.0, 364 / 365, 0.033952)[0]
    expect.raises(ValueError, f, low - 15.0, "call", 1139.57, 684.0, 364 / 365, 0.033952, what="implied_vol(<a call below S - K e^{-rT}>, ...)")


@check("Your tests pass on the firm's implied_vol", category="quality", concept="se.unit_tests",
       feedback="Each test should assert something true of any correct implied_vol: a volatility comes back from its own price, "
       "a price outside the bounds raises ValueError. A test that fails on correct code asserts something false.")
def tests_pass(s):
    expect.true(len(s.tests()) >= 3, f"Write at least three test_ functions; there are {len(s.tests())}.")
    failed = [(n, m) for n, ok, m in s.run_tests({"implied_vol": good}) if not ok]
    if failed:
        expect.true(False, f"`{failed[0][0]}` fails against a correct implied_vol ({failed[0][1]}).")


@check("Your tests catch a solver that gets puts wrong", category="quality", concept="se.unit_tests",
       feedback="Round-trip at least one put: price it at a known volatility with black_scholes and assert the solver returns "
       "that volatility.")
def catch_puts(s):
    s.expect_tests_catch("implied_vol", puts_as_calls, "solves every quote with the call formula")


@check("Your tests catch a solver without a guard", category="quality", concept="se.unit_tests",
       feedback="Assert with pytest.raises(ValueError) that a price outside the no-arbitrage bounds is refused.")
def catch_guard(s):
    s.expect_tests_catch("implied_vol", no_guard, "returns the edge of its bracket for a price outside the bounds")


@check("Your tests catch a solver that stops too early", category="quality", concept="se.unit_tests",
       feedback="Compare the returned volatility with the one you priced at using a tight tolerance, such as 1e-7: a test "
       "with a loose tolerance passes on a solver that is only good to a thousandth.")
def catch_early(s):
    s.expect_tests_catch("implied_vol", stops_early, "stops searching once it is within about 1e-3")
