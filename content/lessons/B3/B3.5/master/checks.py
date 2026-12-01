import math

import numpy as np
from scipy import integrate, stats

from qcheck import check, expect, short

N = 200_000
KEYS = {"expected", "annualised", "p_loss", "p05"}


def a_rule(r, coupon=11.0, barrier=0.70):
    return coupon + (100.0 if r >= barrier else 100.0 * r)


def b_rule(r, participation=0.6, cap=0.30):
    return 100.0 + 100.0 * participation * min(max(r - 1.0, 0.0), cap)


def moments(rule, m, s, breaks):
    """Mean and standard deviation of rule(R) for lognormal R, by integration between the payoff's kinks."""
    density = stats.lognorm(s, scale=math.exp(m))
    edges = [0.0, *breaks, math.inf]
    first = sum(integrate.quad(lambda r: rule(r) * density.pdf(r), a, b, limit=200)[0] for a, b in zip(edges, edges[1:]))
    second = sum(integrate.quad(lambda r: rule(r) ** 2 * density.pdf(r), a, b, limit=200)[0] for a, b in zip(edges, edges[1:]))
    return first, math.sqrt(second - first**2)


A_MEAN, A_SD = moments(a_rule, 0.06, 0.30, [0.70])
B_MEAN, B_SD = moments(b_rule, 0.10, 0.24, [1.0, 1.3])
A_BELOW = float(stats.norm.cdf((math.log(0.70) - 0.06) / 0.30))
A_R05 = math.exp(0.06 + 0.30 * stats.norm.ppf(0.05))
A_P05 = a_rule(A_R05)
# Standard error of a sample 5% quantile: sqrt(q (1 - q) / n) over the payoff's density there,
# which is the lognormal density at the matching relative divided by 100 (the payoff is 11 + 100 R below the barrier).
A_P05_SE = math.sqrt(0.05 * 0.95 / N) / (stats.lognorm(0.30, scale=math.exp(0.06)).pdf(A_R05) / 100)


def run(s, offer, seed, n=N):
    payoff_fn = s.fn("convertible_payoff") if offer == "A" else s.fn("protected_payoff")
    if offer == "A":
        payoff, m, sd, years = (lambda r: payoff_fn(r, 11.0, 0.70)), 0.06, 0.30, 1
    else:
        payoff, m, sd, years = (lambda r: payoff_fn(r, 0.6, 0.30)), 0.10, 0.24, 2
    what = f"summarise(offer {offer}, ..., n={n}, rng)"
    got = s.call("summarise", payoff, m, sd, years, n, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, dict) and set(got) == KEYS, f"`{what}` should be a dict with the keys {sorted(KEYS)}, but it is {short(got)}.")
    return got, what


@check("Offer A's payoff, for numbers and arrays", concept="prob.random_variables",
       feedback="The coupon is always paid. At or above the barrier the note repays 100; below it, 100 times the "
       "relative. Use `np.where` so that the same code handles an array.")
def payoff_a(s):
    for r in (1.4, 0.70, 0.55, 0.0):
        expect.close(float(np.asarray(s.call("convertible_payoff", r, 11.0, 0.70))), a_rule(r), kind="closed_form",
                     what=f"convertible_payoff({r}, 11.0, 0.70)")
    got = s.call("convertible_payoff", np.array([1.4, 0.70, 0.55]), 11.0, 0.70)
    expect.seq_close(list(np.asarray(got)), [a_rule(r) for r in (1.4, 0.70, 0.55)], tol=1e-9,
                     what="convertible_payoff(np.array([1.4, 0.70, 0.55]), 11.0, 0.70)")


@check("Offer B's payoff: the floor, the participation and the cap", concept="prob.random_variables",
       feedback="Count the rise R - 1 only between 0 and the cap: below 1 the note repays exactly 100, above 1 + cap it "
       "pays the same as at the cap. Then add participation times the rise, times 100.")
def payoff_b(s):
    for r in (0.8, 1.0, 1.1, 1.3, 1.5):
        expect.close(float(np.asarray(s.call("protected_payoff", r, 0.6, 0.30))), b_rule(r), kind="closed_form",
                     what=f"protected_payoff({r}, 0.6, 0.30)")
    got = s.call("protected_payoff", np.array([0.8, 1.1, 1.5]), 0.6, 0.30)
    expect.seq_close(list(np.asarray(got)), [b_rule(r) for r in (0.8, 1.1, 1.5)], tol=1e-9,
                     what="protected_payoff(np.array([0.8, 1.1, 1.5]), 0.6, 0.30)")


@check("summarise is reproducible from rng and draws nothing from global state", concept="prob.lotus",
       feedback="Draw the relatives from the `rng` you are given, `np.exp(rng.normal(m, s, n))`; global `np.random` "
       "functions ignore it.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="summarise"), "`summarise` draws from global random state instead of `rng`.")
    payoff_fn = s.fn("protected_payoff")
    s.expect_reproducible("summarise", lambda r: payoff_fn(r, 0.6, 0.30), 0.10, 0.24, 2, 2000)


@check("Offer A: expected payoff, its annual rate and the chance of a loss", category="numerical", concept="prob.lotus",
       feedback="The mean of the payoffs over the simulated relatives estimates E[g(R)], about 107.8. A loss is a payoff "
       "below 100, which for this note means ending below the barrier. Over one year the annual rate is the expected "
       "payoff over 100, minus 1.")
def offer_a(s):
    got, what = run(s, "A", 20261202)
    expect.estimate(got["expected"], A_MEAN, A_SD / math.sqrt(N), what=f'{what}["expected"]')
    expect.close(got["annualised"], got["expected"] / 100 - 1, kind="closed_form", what=f'{what}["annualised"]')
    expect.estimate(got["p_loss"], A_BELOW, math.sqrt(A_BELOW * (1 - A_BELOW) / N), what=f'{what}["p_loss"]')
    expect.estimate(got["p05"], A_P05, A_P05_SE, what=f'{what}["p05"]')


@check("Offer B: expected payoff, its annual rate over two years, no loss, and a 5% quantile of 100", category="numerical",
       concept="fin.compounding",
       feedback="Annualise with compounding: (expected / 100) to the power 1 / years, minus 1. Dividing the total return "
       "by the number of years ignores compounding. B's payoff never falls below 100, and about a third of outcomes are "
       "exactly 100, so its 5% quantile is 100.")
def offer_b(s):
    got, what = run(s, "B", 20261203)
    expect.estimate(got["expected"], B_MEAN, B_SD / math.sqrt(N), what=f'{what}["expected"]')
    expect.close(got["annualised"], (got["expected"] / 100) ** 0.5 - 1, kind="closed_form", what=f'{what}["annualised"]')
    expect.close(got["p_loss"], 0.0, kind="closed_form", what=f'{what}["p_loss"]')
    expect.close(got["p05"], 100.0, kind="closed_form", what=f'{what}["p05"]')


@check("Hidden check", hidden=True, category="numerical", concept="prob.lotus",
       feedback="A hidden case passes a payoff that is a straight line in R, other parameters and another term. "
       "`summarise` must apply whatever payoff function it is given to the simulated relatives, with the m, s and "
       "years it is given.")
def general(s):
    got = s.call("summarise", lambda r: 100 * np.asarray(r), -0.02, 0.15, 3, N, rng=np.random.default_rng(20261204))
    truth = 100 * math.exp(-0.02 + 0.15**2 / 2)
    sd = 100 * math.sqrt((math.exp(0.15**2) - 1) * math.exp(-0.04 + 0.15**2))
    expect.estimate(got["expected"], truth, sd / math.sqrt(N), what="linear payoff")
    expect.close(got["annualised"], (got["expected"] / 100) ** (1 / 3) - 1, kind="closed_form", what="three years")


@check("Hidden check", hidden=True, category="edge", concept="prob.random_variables",
       feedback="A hidden case uses a standard deviation so close to zero that every simulated relative is, to many "
       "decimal places, the same number. The expected payoff and the 5% quantile are then that relative's payoff, and "
       "a loss is either certain or impossible.")
def degenerate(s):
    payoff_fn = s.fn("convertible_payoff")
    # 1e-12 rather than 0: scipy's lognormal and normal reject a scale of exactly 0, and both are correct routes.
    got = s.call("summarise", lambda r: payoff_fn(r, 11.0, 0.70), math.log(0.5), 1e-12, 1, 1000, rng=np.random.default_rng(3))
    expect.close(got["expected"], 61.0, kind="closed_form", what="expected")
    expect.close(got["p05"], 61.0, kind="closed_form", what="p05")
    expect.close(got["p_loss"], 1.0, kind="closed_form", what="p_loss")


@check("Hidden check", hidden=True, category="edge", concept="ds.numpy_vectorisation",
       feedback="A hidden case uses other coupons, barriers, participation rates and caps, including relatives exactly "
       "at the floor and the cap. Use the parameters you are given rather than the offers' numbers.")
def other_terms(s):
    expect.close(float(np.asarray(s.call("protected_payoff", 1.2, 0.8, 0.1))), b_rule(1.2, 0.8, 0.1), kind="closed_form", what="other terms")
    expect.close(float(np.asarray(s.call("protected_payoff", 1.05, 1.0, 0.5))), b_rule(1.05, 1.0, 0.5), kind="closed_form", what="other terms")
    got = s.call("convertible_payoff", np.array([0.85, 0.80, 0.6]), 7.5, 0.80)
    expect.seq_close(list(np.asarray(got)), [a_rule(r, 7.5, 0.80) for r in (0.85, 0.80, 0.6)], tol=1e-9, what="other terms")
