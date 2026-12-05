import math

import numpy as np
from scipy.stats import norm

from qcheck import check, expect, short

CASES = [  # kind, S, K, T, r, vol, q
    ("put", 38.07, 32.0, 731 / 365, 0.025135, 0.486, 0.0),
    ("call", 38.07, 48.0, 731 / 365, 0.025135, 0.486, 0.0),
    ("call", 1139.57, 1026.0, 0.99726, 0.033952, 0.243, 0.0),
    ("put", 100.0, 110.0, 0.25, 0.05, 0.2, 0.03),
    ("call", 50.0, 40.0, 3.0, 0.0, 0.6, 0.02),
]


def bs(kind, S, K, T, r, vol, q=0.0):
    """Black-Scholes as the risk-neutral expectation, written with the forward: e^{-rT} [F N(d1) - K N(d2)]."""
    F = S * math.exp((r - q) * T)
    sd = vol * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    call = math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    return call if kind == "call" else call - math.exp(-r * T) * (F - K)


def moments(kind, S, K, T, r, vol, q=0.0):
    """Exact standard deviation of the discounted payoff under the lognormal law."""
    F = S * math.exp((r - q) * T)
    sd = vol * math.sqrt(T)
    mu = math.log(F) - sd * sd / 2
    a = (math.log(K) - mu) / sd
    e2 = math.exp(2 * mu + 2 * sd * sd)
    e1 = math.exp(mu + sd * sd / 2)
    if kind == "call":
        second = e2 * norm.sf(a - 2 * sd) - 2 * K * e1 * norm.sf(a - sd) + K * K * norm.sf(a)
    else:
        second = K * K * norm.cdf(a) - 2 * K * e1 * norm.cdf(a - sd) + e2 * norm.cdf(a - 2 * sd)
    m = bs(kind, S, K, T, r, vol, q)
    return math.sqrt(math.exp(-2 * r * T) * second - m * m)


def crr(kind, S, K, T, r, vol, n, q=0.0):
    dt = T / n
    u, d = math.exp(vol * math.sqrt(dt)), math.exp(-vol * math.sqrt(dt))
    p = (math.exp((r - q) * dt) - d) / (u - d)
    s = S * u ** np.arange(n, -1, -1) * d ** np.arange(0, n + 1)
    v = np.maximum(s - K, 0) if kind == "call" else np.maximum(K - s, 0)
    for _ in range(n):
        v = math.exp(-r * dt) * (p * v[:-1] + (1 - p) * v[1:])
    return float(v[0])


def label(case):
    kind, S, K, T, r, vol, q = case
    return f"{kind!r}, {S}, {K}, {T:.4f}, {r}, {vol}" + (f", income={q}" if q else "")


@check("The formula on the founder's legs and on other options", concept="deriv.black_scholes",
       feedback="d1 = (ln(S/K) + (r - q + vol^2/2) T) / (vol sqrt T) and d2 = d1 - vol sqrt T. The call is S e^{-qT} N(d1) - "
       "K e^{-rT} N(d2); the put is K e^{-rT} N(-d2) - S e^{-qT} N(-d1). The income yield discounts the spot, not the strike.")
def formula(s):
    for case in CASES:
        expect.close(s.call("black_scholes", *case[:6], income=case[6]), bs(*case), kind="closed_form",
                     what=f"black_scholes({label(case)})")


@check("Parity holds between your call and put", concept="deriv.put_call_parity",
       feedback="Your call less your put must equal S e^{-qT} - K e^{-rT} for any inputs: if it does not, one of the two "
       "formulas has a sign, a discount factor or an N(d) wrong.")
def parity(s):
    for _, S, K, T, r, vol, q in CASES:
        c = s.call("black_scholes", "call", S, K, T, r, vol, income=q)
        p = s.call("black_scholes", "put", S, K, T, r, vol, income=q)
        expect.close(c - p, S * math.exp(-q * T) - K * math.exp(-r * T), tol=1e-9,
                     what=f"black_scholes('call', ...) - black_scholes('put', ...) at S={S}, K={K}")


@check("Near expiry, or with almost no volatility, an option is worth its discounted intrinsic value", category="edge",
       concept="deriv.black_scholes",
       feedback="As vol sqrt(T) shrinks, the option becomes a certain payment: max(S e^{-qT} - K e^{-rT}, 0) for a call. "
       "Large |d1| must not break your formula (norm.cdf handles it).")
def limits(s):
    expect.close(s.call("black_scholes", "call", 38.07, 32.0, 731 / 365, 0.025135, 1e-6), 38.07 - 32 * math.exp(-0.025135 * 731 / 365),
                 tol=1e-6, what="black_scholes('call', 38.07, 32.0, 731 / 365, 0.025135, 1e-6)")
    expect.close(s.call("black_scholes", "put", 38.07, 32.0, 1e-6, 0.025135, 0.486), 0.0, tol=1e-9,
                 what="black_scholes('put', 38.07, 32.0, 1e-6, 0.025135, 0.486)")
    expect.raises(ValueError, s.fn("black_scholes"), "straddle", 38.07, 32.0, 1.0, 0.02, 0.4, what="black_scholes('straddle', ...)")


@check("The tree is Cox-Ross-Rubinstein, and converges to the formula", concept="deriv.monte_carlo_pricing",
       feedback="Use u = exp(vol sqrt(dt)), d = 1/u and p = (exp((r - q) dt) - d) / (u - d); start from the payoffs at the last "
       "step and discount the probability-weighted average back one step at a time.")
def tree(s):
    for case in CASES:
        kind, S, K, T, r, vol, q = case
        expect.close(s.call("binomial_price", kind, S, K, T, r, vol, 50, income=q), crr(kind, S, K, T, r, vol, 50, q),
                     rel=1e-9, what=f"binomial_price({label(case)}, 50)")
    got = s.call("binomial_price", "put", 38.07, 32.0, 731 / 365, 0.025135, 0.486, 2000)
    expect.close(got, bs("put", 38.07, 32.0, 731 / 365, 0.025135, 0.486), tol=0.003,
                 what="binomial_price('put', 38.07, 32.0, 731 / 365, 0.025135, 0.486, 2000)")


@check("Simulated prices lie within four standard errors of the formula", category="numerical",
       concept="deriv.monte_carlo_pricing",
       feedback="Simulate S_T with drift (r - q - vol^2/2) T, not the share's own return, and discount the payoffs at e^{-rT}. "
       "A simulation that misses the formula by many standard errors has the drift, the volatility term or the discounting wrong.")
def simulation(s):
    n = 200_000
    for i, case in enumerate(CASES):
        kind, S, K, T, r, vol, q = case
        got = s.call("monte_carlo_price", kind, S, K, T, r, vol, n, np.random.default_rng(20261201 + i), income=q)
        expect.true(isinstance(got, tuple) and len(got) == 2, f"`monte_carlo_price(...)` should return (price, standard_error); it returned {short(got)}.")
        expect.estimate(got[0], bs(*case), moments(*case) / math.sqrt(n), what=f"monte_carlo_price({label(case)}, {n}, rng)[0]")


@check("The standard error is the payoffs' spread over the square root of n", category="numerical",
       concept="prob.monte_carlo_error",
       feedback="standard_error = e^{-rT} x the sample standard deviation (ddof=1) of the payoffs / sqrt(n). It should halve "
       "when n is multiplied by four.")
def standard_error(s):
    for n in (50_000, 200_000):
        got = s.call("monte_carlo_price", "put", 38.07, 32.0, 731 / 365, 0.025135, 0.486, n, np.random.default_rng(7))
        want = moments("put", 38.07, 32.0, 731 / 365, 0.025135, 0.486) / math.sqrt(n)
        expect.close(got[1], want, rel=0.03, what=f"monte_carlo_price('put', ..., {n}, rng)[1]")


@check("Every draw comes from the rng you are given", category="quality", concept="se.reproducibility",
       feedback="Take every random number from `rng` (rng.standard_normal(n)); never from np.random.normal or the random "
       "module, so that a seed reproduces a price exactly.")
def reproducible(s):
    s.expect_reproducible("monte_carlo_price", "call", 38.07, 48.0, 731 / 365, 0.025135, 0.486, 1000)
    expect.true(not s.uses_global_random(within="monte_carlo_price"), "`monte_carlo_price` draws from numpy's global generator.")
