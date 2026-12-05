import math

import numpy as np
from scipy.stats import norm

from qcheck import check, expect, short


def bs(kind, S, K, T, r, v):
    F = S * math.exp(r * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    c = math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    delta = norm.cdf(d1)
    return (c, delta) if kind == "call" else (c - math.exp(-r * T) * (F - K), delta - 1)


def ref_error(times, path, kind, K, r, v, every=1):
    """One path at a time, written as the seller's account: shares, cash, interest, payoff."""
    T = times[-1]
    premium, shares = bs(kind, path[0], K, T, r, v)
    account = premium - shares * path[0]
    for i in range(1, len(times)):
        account *= math.exp(r * (times[i] - times[i - 1]))
        if i == len(times) - 1:
            break
        if i % every == 0:
            target = bs(kind, path[i], K, T - times[i], r, v)[1]
            account -= (target - shares) * path[i]
            shares = target
    owed = max(path[-1] - K, 0) if kind == "call" else max(K - path[-1], 0)
    return account + shares * path[-1] - owed


def paths(seed, n, m, S=100.0):
    rng = np.random.default_rng(seed)
    return S * np.exp(np.hstack([np.zeros((n, 1)), np.cumsum(rng.normal(0.0, 0.02, (n, m - 1)), axis=1)]))


@check("Paths start at the spot and drift at the real-world rate", category="numerical", concept="deriv.delta_hedging",
       feedback="Each step multiplies by exp((drift - vol^2/2) dt + vol sqrt(dt) Z), so the mean final price is "
       "spot e^{drift x years}. The first column is the spot itself.")
def paths_ok(s):
    n = 50_000
    got = np.asarray(s.call("simulate_paths", 100.0, 1.0, 0.08, 0.25, 12, n, np.random.default_rng(20261270)), dtype=float)
    expect.true(got.shape == (n, 13), f"`simulate_paths(100.0, 1.0, 0.08, 0.25, 12, {n}, rng)` should have shape ({n}, 13); it has {got.shape}.")
    expect.true(np.allclose(got[:, 0], 100.0), "The first column should be the spot.")
    F = 100 * math.exp(0.08)
    expect.estimate(got[:, -1].mean(), F, F * math.sqrt(math.exp(0.0625) - 1) / math.sqrt(n), what="the mean final price")
    s.expect_reproducible("simulate_paths", 100.0, 1.0, 0.08, 0.25, 12, 10)
    expect.true(not s.uses_global_random(within="simulate_paths"), "`simulate_paths` draws from numpy's global generator.")


@check("The seller's hedging error along given paths", concept="deriv.delta_hedging",
       feedback="Sell at the Black-Scholes price, hold delta, grow the cash at e^{r dt} every row, rebalance on rows with "
       "i % every == 0 before the last, and at the end sell the holding and pay the payoff. The error is the cash left.")
def errors(s):
    t = np.linspace(0, 0.5, 31)
    for kind, K, every in (("call", 100.0, 1), ("put", 95.0, 1), ("put", 105.0, 5), ("call", 110.0, 7)):
        p = paths(20261271, 4, 31)
        for row in p[:2]:
            got = s.call("delta_hedge_error", t, row, kind, K, 0.03, 0.25, every=every)
            expect.close(got, ref_error(t, row, kind, K, 0.03, 0.25, every), tol=1e-9,
                         what=f"delta_hedge_error(times, a path, '{kind}', {K}, 0.03, 0.25, every={every})")


@check("Many paths at once give each path's error", category="edge", concept="deriv.delta_hedging",
       feedback="With a 2-D array of paths, return one error per row, the same as hedging each path on its own; with a "
       "1-D path, a single number.")
def many(s):
    t = np.linspace(0, 1.0, 26)
    p = paths(20261272, 6, 26)
    got = np.asarray(s.call("delta_hedge_error", t, p, "put", 100.0, 0.02, 0.3, every=1), dtype=float)
    expect.true(got.shape == (6,), f"`delta_hedge_error(times, six paths, ...)` should give six errors; it gave {short(got)}.")
    expect.seq_close(list(got), [ref_error(t, row, "put", 100.0, 0.02, 0.3) for row in p], tol=1e-9, what="delta_hedge_error(times, six paths, ...)")


@check("Uneven dates: interest accrues over each gap", category="edge", concept="deriv.delta_hedging",
       feedback="On real data a Friday-to-Monday step is 3/365 of a year: grow the cash by exp(rate x (t_i - t_{i-1})) for "
       "each gap, and use the remaining time times[-1] - times[i] in each delta.")
def uneven(s):
    t = np.array([0, 1, 2, 5, 6, 7, 8, 9, 12, 13, 14]) / 365
    path = np.array([50.0, 50.4, 49.9, 51.2, 50.7, 52.0, 51.1, 50.2, 49.0, 49.5, 48.7])
    expect.close(s.call("delta_hedge_error", t, path, "call", 50.0, 0.04, 0.35), ref_error(t, path, "call", 50.0, 0.04, 0.35),
                 tol=1e-9, what="delta_hedge_error(uneven times, a path, 'call', 50.0, 0.04, 0.35)")


@check("Hedge face, breakeven fall and annual cost", concept="deriv.hedge_cost",
       feedback="Face = 100 x position DV01 / hedge DV01 per 100. The put pays back its premium when the price falls to "
       "strike - premium: a fall of 1 - (strike - premium) / spot. Annual cost = premium / spot / years.")
def costs(s):
    s.expect_call("hedge_face", 5129.0, 0.1707, returns=100 * 5129.0 / 0.1707, tol=1e-6)
    s.expect_call("breakeven_fall", 1139.57, 1026.0, 68.37, returns=1 - (1026.0 - 68.37) / 1139.57, tol=1e-12)
    s.expect_call("annual_cost", 68.37, 1139.57, 364 / 365, returns=68.37 / 1139.57 / (364 / 365), tol=1e-12)
    s.expect_call("annual_cost", 6.68, 38.07, 731 / 365, returns=6.68 / 38.07 / (731 / 365), tol=1e-12)


@check("No rebalancing: a static hedge", category="edge", concept="deriv.delta_hedging",
       feedback="With `every` larger than the path, the delta bought at the start is held to expiry; the cash still grows at "
       "the rate over every gap.")
def static(s):
    t = np.linspace(0, 1.0, 13)
    p = paths(20261273, 1, 13)[0]
    expect.close(s.call("delta_hedge_error", t, p, "call", 100.0, 0.03, 0.25, every=100), ref_error(t, p, "call", 100.0, 0.03, 0.25, 100),
                 tol=1e-9, what="delta_hedge_error(..., every=100)")


@check("The face scales with the position", category="edge", concept="deriv.duration_hedging",
       feedback="Twice the DV01 needs twice the face; a hedge bond with twice the DV01 per 100 needs half the face.")
def face_scaling(s):
    one = s.call("hedge_face", 1000.0, 0.05)
    expect.close(s.call("hedge_face", 2000.0, 0.05), 2 * one, rel=1e-12, what="hedge_face(2000.0, 0.05)")
    expect.close(s.call("hedge_face", 1000.0, 0.10), one / 2, rel=1e-12, what="hedge_face(1000.0, 0.10)")
