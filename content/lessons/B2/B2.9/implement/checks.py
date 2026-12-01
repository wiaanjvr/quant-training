import numpy as np
from scipy.optimize import minimize_scalar

from qcheck import check, expect, short

VOL = np.array([0.16, 0.06, 0.15])
COV = np.outer(VOL, VOL) * np.array([[1.0, 0.2, 0.0], [0.2, 1.0, 0.1], [0.0, 0.1, 1.0]])
MU = np.array([0.07, 0.035, 0.04])
COV4 = np.array([[0.0400, 0.0120, -0.0040, 0.0090],
                 [0.0120, 0.0225, 0.0015, 0.0060],
                 [-0.0040, 0.0015, 0.0100, -0.0010],
                 [0.0090, 0.0060, -0.0010, 0.0324]])
MU4 = np.array([0.08, 0.065, 0.035, 0.07])


def ref_budget(cov, budget=1.0):
    """w = budget * inv(cov) 1 / (1' inv(cov) 1), lambda = 2 budget / (1' inv(cov) 1): the textbook formula."""
    ones = np.ones(len(cov))
    x = np.linalg.inv(cov) @ ones
    a = ones @ x
    return budget * x / a, 2 * budget / a


def ref_target(cov, mu, t):
    """With A = 1' inv 1, B = 1' inv mu, C = mu' inv mu, the 2 x 2 system for (lambda, gamma)."""
    inv = np.linalg.inv(cov)
    ones = np.ones(len(cov))
    a, b, c = ones @ inv @ ones, ones @ inv @ mu, mu @ inv @ mu
    lam, gam = np.linalg.solve(np.array([[a, b], [b, c]]) / 2, np.array([1.0, t]))
    return inv @ (lam * ones + gam * mu) / 2, lam, gam


def expect_vector(actual, expected, what, **tol):
    expect.true(isinstance(actual, np.ndarray) and actual.shape == expected.shape,
                f"`{what}` should be an array of shape {expected.shape}, but it is {short(actual)}.")
    for i in range(len(expected)):
        expect.close(float(actual[i]), float(expected[i]), what=f"{what}[{i}]", **tol)


@check(
    "two_asset_min_variance: the closed form",
    concept="calc.lagrange_multipliers",
    feedback="w1 = (sd2^2 - cov12) / (sd1^2 + sd2^2 - 2 cov12) with cov12 = rho sd1 sd2; the variance is "
    "(sd1^2 sd2^2 - cov12^2) over the same denominator, and the multiplier is twice the variance.",
)
def two_assets(s):
    for sd1, sd2, rho in ((0.20, 0.10, 0.0), (0.16, 0.06, 0.2), (0.166, 0.044, -0.45)):
        got = s.call("two_asset_min_variance", sd1, sd2, rho)
        expect.true(isinstance(got, tuple) and len(got) == 4, f"`two_asset_min_variance` should return (w1, w2, variance, multiplier), but it returned {short(got)}.")
        variance = lambda w: w**2 * sd1**2 + (1 - w) ** 2 * sd2**2 + 2 * w * (1 - w) * rho * sd1 * sd2
        best = minimize_scalar(variance, bounds=(-5, 5), method="bounded", options={"xatol": 1e-12}).x
        label = f"two_asset_min_variance({sd1}, {sd2}, {rho})"
        expect.close(float(got[0]), best, kind="numerical", what=f"{label}[0]")
        expect.close(float(got[0]) + float(got[1]), 1.0, kind="closed_form", what=f"{label}[0] + {label}[1]")
        expect.close(float(got[2]), variance(best), kind="numerical", what=f"{label}[2]")
        expect.close(float(got[3]), 2 * variance(best), kind="numerical", what=f"{label}[3]")


@check(
    "two_asset_min_variance can sell short",
    category="edge",
    concept="calc.lagrange_multipliers",
    feedback="Nothing in the Lagrange conditions forbids a negative weight. With volatilities 0.10 and 0.20 and a "
    "correlation of 0.9 the formula gives w1 = 1.571 and w2 = -0.571. Do not clip it.",
)
def short_sale(s):
    got = s.call("two_asset_min_variance", 0.10, 0.20, 0.9)
    expect.close(float(got[0]), 0.022 / 0.014, kind="closed_form", what="two_asset_min_variance(0.10, 0.20, 0.9)[0]")


@check(
    "min_variance: weights, multiplier and equal marginal variances",
    concept="calc.lagrange_multipliers",
    feedback="Solve the (n + 1) x (n + 1) system [[2 cov, -1], [1', 0]] [w; lambda] = [0; budget]. At the answer every "
    "holding's marginal variance, 2 (cov w)_i, equals the multiplier.",
)
def several(s):
    for cov in (COV, COV4):
        got = s.call("min_variance", cov.copy())
        expect.true(isinstance(got, tuple) and len(got) == 2, f"`min_variance(cov)` should return (weights, multiplier), but it returned {short(got)}.")
        w_ref, lam_ref = ref_budget(cov)
        expect_vector(got[0], w_ref, f"min_variance(cov with {len(cov)} assets)[0]", kind="closed_form", tol=1e-12)
        expect.close(float(got[1]), lam_ref, kind="closed_form", what=f"min_variance(cov with {len(cov)} assets)[1]")


@check(
    "The budget's multiplier is a derivative",
    category="numerical",
    concept="calc.lagrange_multipliers",
    feedback="With weights adding up to a budget c, the least variance is c^2 times its value at c = 1, so its derivative "
    "at c is 2 c times that. Your multiplier at budget c must match a central difference of your own least variance.",
)
def budget_price(s):
    least = lambda c: float(s.call("min_variance", COV4.copy(), c)[0] @ COV4 @ s.call("min_variance", COV4.copy(), c)[0])
    lam = float(s.call("min_variance", COV4.copy(), 1.5)[1])
    expect.close(lam, (least(1.5 + 1e-5) - least(1.5 - 1e-5)) / 2e-5, kind="numerical", what="min_variance(cov, 1.5)[1] against a central difference")
    expect.close(lam, ref_budget(COV4, 1.5)[1], kind="closed_form", what="min_variance(cov, 1.5)[1]")


@check(
    "min_variance_for_return: weights and both multipliers",
    concept="calc.lagrange_multipliers",
    feedback="Add the return constraint to the system: a column of -mu in the stationarity rows, a row of mu, and the "
    "target on the right. At the answer, 2 (cov w)_i = lambda + gamma mu_i for every holding.",
)
def with_target(s):
    for cov, mu, t in ((COV, MU, 0.05), (COV4, MU4, 0.06)):
        got = s.call("min_variance_for_return", cov.copy(), mu.copy(), t)
        expect.true(isinstance(got, tuple) and len(got) == 3, f"`min_variance_for_return` should return (weights, budget_multiplier, return_multiplier), but it returned {short(got)}.")
        w_ref, lam_ref, gam_ref = ref_target(cov, mu, t)
        label = f"min_variance_for_return(cov with {len(cov)} assets, mu, {t})"
        expect_vector(got[0], w_ref, f"{label}[0]", kind="closed_form", tol=1e-12)
        expect.close(float(got[1]), lam_ref, kind="closed_form", tol=1e-12, what=f"{label}[1]")
        expect.close(float(got[2]), gam_ref, kind="closed_form", what=f"{label}[2]")


@check(
    "target_sensitivity equals the return multiplier",
    category="numerical",
    concept="calc.lagrange_multipliers",
    feedback="Re-solve at target + h and target - h and take the central difference of the least variance. The envelope "
    "theorem says it equals gamma: the multiplier is the price of a unit of required return.",
)
def frontier_slope(s):
    for cov, mu, t in ((COV, MU, 0.05), (COV4, MU4, 0.055)):
        got = s.call("target_sensitivity", cov.copy(), mu.copy(), t, 1e-5)
        expect.close(float(got), ref_target(cov, mu, t)[2], kind="numerical", what=f"target_sensitivity(cov with {len(cov)} assets, mu, {t}, 1e-5)")


@check(
    "Nothing you are given is modified",
    category="quality",
    concept="fin.portfolio_weights",
    feedback="Build the linear system in a new array. Writing 2 * cov into the caller's matrix changes their covariance.",
)
def untouched(s):
    s.expect_no_mutation("min_variance", COV4.copy())
    s.expect_no_mutation("min_variance_for_return", COV4.copy(), MU4.copy(), 0.06)
