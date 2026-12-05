import math

import numpy as np
from scipy.stats import norm

from qcheck import check, expect, short

S, K, T, R, V = 38.07, 32.0, 731 / 365, 0.025135, 0.4860
ASIAN = (2.66657, 0.000175, 4.3023)          # reference value, its standard error, payoff sd (discounted), 8M paths
ASIAN_B = (2.560535, 0.000104, 5.3939)       # S 100, K 90, T 1, r 0.03, vol 0.30, 12 steps
FIELDS = {"plain_put": "number", "asian_put": "number", "asian_standard_error": "number", "asian_discount": "number",
          "prob_below_floor": "number", "risk_neutral_is_forecast": "bool", "explanation": "text"}


def bs(kind, S, K, T, r, v, q=0.0):
    F = S * math.exp((r - q) * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    c = math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    return c if kind == "call" else c - math.exp(-r * T) * (F - K)


def payoff_sd(kind, S, K, T, r, v, q=0.0):
    F = S * math.exp((r - q) * T)
    sd = v * math.sqrt(T)
    mu = math.log(F) - sd * sd / 2
    a = (math.log(K) - mu) / sd
    e2, e1 = math.exp(2 * mu + 2 * sd * sd), math.exp(mu + sd * sd / 2)
    if kind == "call":
        second = e2 * norm.sf(a - 2 * sd) - 2 * K * e1 * norm.sf(a - sd) + K * K * norm.sf(a)
    else:
        second = K * K * norm.cdf(a) - 2 * K * e1 * norm.cdf(a - sd) + e2 * norm.cdf(a - 2 * sd)
    return math.sqrt(math.exp(-2 * r * T) * second - bs(kind, S, K, T, r, v, q) ** 2)


def paths(s, *args, **kwargs):
    got = s.call("simulate_paths", *args, **kwargs)
    arr = np.asarray(got, dtype=float)
    n, steps = args[5], args[4]
    expect.true(arr.shape == (n, steps + 1), f"`simulate_paths(..., steps={steps}, n={n}, rng)` should have shape ({n}, {steps + 1}); it has {arr.shape}.")
    return arr


def priced(s, payoff, arr, r, T):
    got = s.call("price_payoff", payoff, arr, r, T)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`price_payoff(...)` should return (price, standard_error); it returned {short(got)}.")
    return float(got[0]), float(got[1])


@check("Paths start at today's price and drift at the riskless rate", category="numerical", concept="deriv.risk_neutral",
       feedback="Under risk-neutral valuation the share's expected price at T is the forward, S e^{(r - q)T}: each step multiplies "
       "by exp((r - q - vol^2/2) dt + vol sqrt(dt) Z). The first column is today's price.")
def drift(s):
    n = 100_000
    arr = paths(s, 100.0, 2.0, 0.04, 0.3, 8, n, np.random.default_rng(20261220), income=0.01)
    expect.true(np.allclose(arr[:, 0], 100.0), "The first column of every path should be today's price.")
    F = 100.0 * math.exp(0.03 * 2.0)
    se = F * math.sqrt(math.exp(0.09 * 2.0) - 1) / math.sqrt(n)
    expect.estimate(arr[:, -1].mean(), F, se, what="the mean final price of 100,000 paths")


@check("Steps have the stated volatility", category="numerical", concept="deriv.monte_carlo_pricing",
       feedback="Each log step should have standard deviation vol sqrt(dt), with dt = years / steps, and mean "
       "(r - q - vol^2/2) dt. Check that you scale by sqrt(dt), not dt, and use equally spaced steps.")
def volatility(s):
    n, steps = 20_000, 24
    arr = paths(s, S, T, R, V, steps, n, np.random.default_rng(20261221))
    logs = np.diff(np.log(arr), axis=1).ravel()
    dt = T / steps
    expect.estimate(logs.std(ddof=1), V * math.sqrt(dt), V * math.sqrt(dt) / math.sqrt(2 * len(logs)), what="the standard deviation of the log steps")
    expect.estimate(logs.mean(), (R - V * V / 2) * dt, V * math.sqrt(dt) / math.sqrt(len(logs)), what="the mean of the log steps")


@check("A payoff priced from given paths", concept="deriv.monte_carlo_pricing",
       feedback="Discount each path's payoff by e^{-rT}; the price is their mean and the standard error their sample standard "
       "deviation (ddof=1) over the square root of the number of paths.")
def pricing(s):
    rng = np.random.default_rng(5)
    arr = 40 * np.exp(np.cumsum(rng.normal(0, 0.1, (500, 6)), axis=1))
    pay = np.maximum(45 - arr.max(axis=1), 0)
    want = math.exp(-0.03 * 1.5) * pay
    price, se = priced(s, lambda p: np.maximum(45 - p.max(axis=1), 0), arr, 0.03, 1.5)
    expect.close(price, want.mean(), tol=1e-12, what="price_payoff(a lookback payoff, given paths, 0.03, 1.5)[0]")
    expect.close(se, want.std(ddof=1) / math.sqrt(500), rel=0.01, what="price_payoff(a lookback payoff, given paths, 0.03, 1.5)[1]")


@check("Every draw comes from the rng you are given", category="quality", concept="se.reproducibility",
       feedback="Take every random number from `rng`, never from np.random's global functions, so that one seed "
       "reproduces every path.")
def reproducible(s):
    s.expect_reproducible("simulate_paths", 38.07, 1.0, 0.02, 0.4, 5, 50)
    expect.true(not s.uses_global_random(within="simulate_paths"), "`simulate_paths` draws from numpy's global generator.")


@check("FINDINGS for the bank's two puts", concept="deriv.monte_carlo_pricing",
       feedback="plain_put is Black-Scholes; asian_put averages the 24 closes after today (not today's) and its standard "
       "error must be below 0.01, which takes about 200,000 paths; prob_below_floor is N(-d2); and a risk-neutral "
       "probability is a pricing weight.")
def findings(s):
    found = s.findings(FIELDS)
    plain = bs("put", S, K, T, R, V)
    expect.close(found["plain_put"], plain, kind="closed_form", what='FINDINGS["plain_put"]')
    se = float(found["asian_standard_error"])
    expect.true(0 < se < 0.01, f'FINDINGS["asian_standard_error"] is {se:.4g}: simulate enough paths for a standard error below 0.01.')
    expect.estimate(found["asian_put"], ASIAN[0], math.hypot(se, ASIAN[1]), what='FINDINGS["asian_put"]')
    expect.close(found["asian_discount"], 1 - float(found["asian_put"]) / plain, tol=1e-9, what='FINDINGS["asian_discount"]')
    d2 = (math.log(S / K) + (R - V * V / 2) * T) / (V * math.sqrt(T))
    expect.close(found["prob_below_floor"], norm.cdf(-d2), tol=0.005, what='FINDINGS["prob_below_floor"]')
    expect.true(found["risk_neutral_is_forecast"] is False or str(found["risk_neutral_is_forecast"]) == "False",
                'FINDINGS["risk_neutral_is_forecast"]: does a pricing weight in which every asset earns the riskless rate forecast anything?')


@check("Hidden check", hidden=True, category="numerical", concept="deriv.black_scholes",
       feedback="On hidden inputs, plain calls and puts priced through your paths must agree with Black-Scholes within a few "
       "standard errors, with and without income. A mismatch points at the drift, the volatility term or the discounting.")
def vanilla(s):
    n = 100_000
    for i, (kind, S0, K0, T0, r0, v0, q0, steps) in enumerate((("call", 100.0, 110.0, 1.5, 0.04, 0.25, 0.02, 6),
                                                              ("put", 1139.57, 1026.0, 0.99726, 0.033952, 0.24, 0.0, 4))):
        arr = paths(s, S0, T0, r0, v0, steps, n, np.random.default_rng(20261230 + i), income=q0)
        pay = (lambda p, K0=K0: np.maximum(p[:, -1] - K0, 0)) if kind == "call" else (lambda p, K0=K0: np.maximum(K0 - p[:, -1], 0))
        price, _ = priced(s, pay, arr, r0, T0)
        expect.estimate(price, bs(kind, S0, K0, T0, r0, v0, q0), payoff_sd(kind, S0, K0, T0, r0, v0, q0) / math.sqrt(n),
                        what=f"a hidden {kind} priced through simulate_paths and price_payoff")


@check("Hidden check", hidden=True, category="numerical", concept="deriv.monte_carlo_pricing",
       feedback="A hidden average-price put on other inputs, and a digital option paying 1 if the share ends above the strike, "
       "must come out within a few standard errors of their reference values: the average is over the closes after today, "
       "and the digital's price is e^{-rT} N(d2).")
def other_payoffs(s):
    n = 120_000
    arr = paths(s, 100.0, 1.0, 0.03, 0.30, 12, n, np.random.default_rng(20261240))
    price, _ = priced(s, lambda p: np.maximum(90 - p[:, 1:].mean(axis=1), 0), arr, 0.03, 1.0)
    expect.estimate(price, ASIAN_B[0], math.hypot(ASIAN_B[2] / math.sqrt(n), ASIAN_B[1]), what="a hidden average-price put")
    price, _ = priced(s, lambda p: (p[:, -1] > 105).astype(float), arr, 0.03, 1.0)
    d2 = (math.log(100 / 105) + (0.03 - 0.045) * 1.0) / 0.30
    p = norm.cdf(d2)
    expect.estimate(price, math.exp(-0.03) * p, math.exp(-0.03) * math.sqrt(p * (1 - p) / n), what="a hidden digital option")
