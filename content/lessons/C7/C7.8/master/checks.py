import math

import numpy as np
from scipy.stats import norm

from qcheck import check, expect, short

KEYS = ["delta", "gamma", "vega", "theta", "rho"]
S, T, R, V = 46.14, 650 / 365, 0.025388, 0.4549
FIELDS = {"position_delta": "number", "position_gamma": "number", "position_vega": "number", "position_theta": "number",
          "crash_full": "number", "crash_delta_gamma": "number", "crash_error": "number", "call_delta_simulated": "number",
          "call_delta_standard_error": "number", "explanation": "text"}


def bs(kind, S, K, T, r, v, q=0.0):
    F = S * math.exp((r - q) * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    c = math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    return c if kind == "call" else c - math.exp(-r * T) * (F - K)


def exact(kind, S, K, T, r, v, q=0.0):
    sd = v * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + v * v / 2) * T) / sd
    d2 = d1 - sd
    eq, er, pdf = math.exp(-q * T), math.exp(-r * T), norm.pdf(d1)
    common = -S * eq * pdf * v / (2 * math.sqrt(T))
    if kind == "call":
        return {"delta": eq * norm.cdf(d1), "gamma": eq * pdf / (S * sd), "vega": S * eq * pdf * math.sqrt(T),
                "theta": common - r * K * er * norm.cdf(d2) + q * S * eq * norm.cdf(d1), "rho": K * T * er * norm.cdf(d2)}
    return {"delta": -eq * norm.cdf(-d1), "gamma": eq * pdf / (S * sd), "vega": S * eq * pdf * math.sqrt(T),
            "theta": common + r * K * er * norm.cdf(-d2) - q * S * eq * norm.cdf(-d1), "rho": -K * T * er * norm.cdf(-d2)}


def position(s, t, r, v):
    return s + bs("put", s, 32.0, t, r, v) - bs("call", s, 50.0, t, r, v)


def position_exact():
    p, c = exact("put", S, 32.0, T, R, V), exact("call", S, 50.0, T, R, V)
    return {k: p[k] - c[k] + (1.0 if k == "delta" else 0.0) for k in KEYS}


def compare(got, want, label, spot):
    expect.true(isinstance(got, dict) and all(k in got for k in KEYS), f"`bump_greeks({label})` should be a dict with {KEYS}; it gave {short(got)}.")
    for k in KEYS:
        rel = 1e-3 if k == "gamma" else 1e-5
        floor = {"delta": 1e-9, "gamma": 1e-9 / spot, "vega": 1e-9 * spot, "theta": 1e-9 * spot, "rho": 1e-9 * spot}[k]
        expect.close(got[k], want[k], rel=rel, tol=floor, what=f"bump_greeks({label})['{k}']")


def pathwise_se(S, K, T, r, v, n):
    """Exact standard error of the pathwise call delta e^{-rT} (S_T / S) 1{S_T > K}."""
    sd = v * math.sqrt(T)
    d1 = (math.log(S / K) + (r + v * v / 2) * T) / sd
    second = math.exp((2 * r + v * v) * T) * norm.cdf(d1 + sd)
    return math.sqrt(math.exp(-2 * r * T) * second - norm.cdf(d1) ** 2) / math.sqrt(n)


@check("Bumped Greeks of Isobel's position", concept="deriv.greeks_numerical",
       feedback="Central differences on the pricing function you are given: spot steps a small fraction of the spot, a larger "
       "one for gamma's second difference, vol and rate steps around 1e-4, and theta as minus the derivative in years.")
def isobel(s):
    compare(s.call("bump_greeks", position, S, T, R, V), position_exact(), "Isobel's position, 46.14, 650 / 365, ...", S)


@check("FINDINGS for Isobel's position and the crash", concept="calc.taylor",
       feedback="The position Greeks from your bump_greeks; the crash revalues share + put - call at 0.7 x spot with "
       "everything else unchanged; delta-gamma is delta dS + gamma dS^2 / 2 with dS = -0.3 x spot; the error is estimate "
       "minus full.")
def findings(s):
    found = s.findings(FIELDS)
    want = position_exact()
    for k in ("delta", "vega", "theta"):
        expect.close(found[f"position_{k}"], want[k], rel=1e-5, tol=1e-9, what=f'FINDINGS["position_{k}"]')
    expect.close(found["position_gamma"], want["gamma"], rel=1e-3, tol=1e-9, what='FINDINGS["position_gamma"]')
    dS = -0.3 * S
    full = position(S + dS, T, R, V) - position(S, T, R, V)
    est = want["delta"] * dS + 0.5 * want["gamma"] * dS * dS
    expect.close(found["crash_full"], full, tol=1e-6, what='FINDINGS["crash_full"]')
    expect.close(found["crash_delta_gamma"], est, tol=2e-3, what='FINDINGS["crash_delta_gamma"]')
    expect.close(found["crash_error"], float(found["crash_delta_gamma"]) - float(found["crash_full"]), tol=1e-9, what='FINDINGS["crash_error"]')


@check("The simulated delta of the 50 call", category="numerical", concept="deriv.monte_carlo_pricing",
       feedback="Draw the normals once and price the call at spot + h and spot - h with the same draws; the per-path "
       "differences, discounted and divided by 2h, average to the delta. Their standard error should be about 0.002 for "
       "200,000 draws; a much larger one means the two prices do not share their draws.")
def simulated(s):
    found = s.findings(FIELDS)
    se = pathwise_se(S, 50.0, T, R, V, 200_000)
    expect.close(found["call_delta_standard_error"], se, rel=0.15, what='FINDINGS["call_delta_standard_error"]')
    expect.estimate(found["call_delta_simulated"], exact("call", S, 50.0, T, R, V)["delta"], se, what='FINDINGS["call_delta_simulated"]')


@check("Every draw comes from the rng you are given", category="quality", concept="se.reproducibility",
       feedback="Take the draws from `rng` only, so that a seed reproduces the delta exactly; and report in FINDINGS exactly "
       "what simulated_delta returns for 200,000 draws from np.random.default_rng(20261201).")
def reproducible(s):
    s.expect_reproducible("simulated_delta", lambda x: np.maximum(x - 50.0, 0.0), S, T, R, V, 2000)
    expect.true(not s.uses_global_random(within="simulated_delta"), "`simulated_delta` draws from numpy's global generator.")
    found = s.findings(FIELDS)
    again = s.call("simulated_delta", lambda x: np.maximum(x - 50.0, 0.0), S, T, R, V, 200_000, np.random.default_rng(20261201))
    expect.close(found["call_delta_simulated"], again[0], tol=1e-12, what='FINDINGS["call_delta_simulated"] against a rerun with the stated seed')


@check("Hidden check", hidden=True, category="numerical", concept="deriv.greeks_numerical",
       feedback="On hidden pricers the spot runs from under 1 to over 5,000 and the expiry from a week to five years. Steps "
       "fixed in euros, or a time step larger than a short option's life, lose the accuracy the brief asks for: scale the spot "
       "and time steps with the inputs.")
def scales(s):
    for kind, S0, K0, T0, r0, v0, q0 in (("call", 0.85, 0.80, 0.5, 0.02, 0.6, 0.0), ("put", 5210.0, 5000.0, 5.0, 0.04, 0.18, 0.02),
                                         ("call", 100.0, 100.0, 7 / 365, 0.03, 0.25, 0.0), ("put", 1139.57, 1026.0, 0.99726, 0.033952, 0.243, 0.0)):
        f = lambda s_, t, r, v, kind=kind, K0=K0, q0=q0: bs(kind, s_, K0, t, r, v, q0)  # noqa: E731
        compare(s.call("bump_greeks", f, S0, T0, r0, v0), exact(kind, S0, K0, T0, r0, v0, q0), f"a hidden {kind}", S0)


@check("Hidden check", hidden=True, category="numerical", concept="deriv.delta_gamma",
       feedback="A hidden put's simulated delta must lie within a few standard errors of -N(-d1), with the standard error the "
       "shared draws give. Check the sign of the payoff's change and the discounting.")
def put_delta(s):
    n = 150_000
    got = s.call("simulated_delta", lambda x: np.maximum(90.0 - x, 0.0), 100.0, 1.0, 0.03, 0.3, n, np.random.default_rng(20261250))
    sd = 0.3
    d1 = (math.log(100 / 90) + (0.03 + 0.045)) / sd
    # pathwise put delta: -e^{-rT} (S_T / S) 1{S_T < K}
    second = math.exp(2 * 0.03 + 0.09) * norm.cdf(-(d1 + sd))
    se = math.sqrt(math.exp(-0.06) * second - norm.cdf(-d1) ** 2) / math.sqrt(n)
    expect.estimate(got[0], -norm.cdf(-d1), se, what="the simulated delta of a hidden put")


@check("The crash by full revaluation", concept="deriv.delta_gamma",
       feedback="crash_full revalues the whole position, share + put - call, at 0.7 x 46.14 with time, rate and volatility "
       "unchanged; it is not delta times the move.")
def crash(s):
    found = s.findings(FIELDS)
    expect.close(found["crash_full"], position(0.7 * S, T, R, V) - position(S, T, R, V), tol=1e-6, what='FINDINGS["crash_full"]')
    expect.true(float(found["crash_full"]) > -0.3 * S, "The protected position should lose less than the share alone in the crash.")
