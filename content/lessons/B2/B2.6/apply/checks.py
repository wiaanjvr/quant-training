import cmath
import math

import numpy as np
from scipy.optimize import brentq

from qcheck import check, expect, short


def chance(s, s50, w):
    return 1 / (1 + math.exp(-(s - s50) / w))


def u(s, s50, w, lam):
    return chance(s, s50, w) - lam * s


def slope_by_complex_step(s, s50, w, lam):
    """dU/ds by the complex step: exact to rounding, and independent of the chain rule."""
    t = 1e-30
    z = complex(s, t)
    return ((1 / (1 + cmath.exp(-(z - s50) / w))) - lam * z).imag / t


def ref_stationary(s50, w, lam):
    """Roots of U' located by brentq on a fine grid, classified by the sign change of U'."""
    slope = lambda s: slope_by_complex_step(s, s50, w, lam)
    grid = np.linspace(s50 - 40 * w, s50 + 40 * w, 4001)
    found = []
    for a, b in zip(grid[:-1], grid[1:]):
        if slope(a) * slope(b) < 0:
            root = brentq(slope, a, b, xtol=1e-15)
            found.append((root, "minimum" if slope(a) < 0 else "maximum"))
    return found


def ref_best(s50, w, lam, s_max):
    grid = [0.0, s_max] + [r for r, kind in ref_stationary(s50, w, lam) if kind == "maximum" and 0 <= r <= s_max]
    return max(grid, key=lambda s: u(s, s50, w, lam))


def expect_points(s, args):
    got = s.call("stationary_rates", *args)
    want = ref_stationary(*args)
    what = f"stationary_rates{args}"
    expect.true(isinstance(got, list), f"`{what}` should return a list of (rate, kind) tuples, but it returned {short(got)}.")
    expect.true(len(got) == len(want), f"`{what}` gave {len(got)} point(s), {short(got)}; there should be {len(want)}.")
    for i, ((rate, kind), (want_rate, want_kind)) in enumerate(zip(got, want)):
        expect.close(rate, want_rate, kind="numerical", what=f"{what}[{i}][0]")
        expect.equal(kind, want_kind, what=f"{what}[{i}][1]")


@check(
    "funding_chance: research's logistic curve, for numbers and arrays",
    concept="calc.exp_log",
    feedback="p(s) = 1 / (1 + exp(-(s - s50) / w)). It is exactly one half at s50, and NumPy's exp makes it work on an "
    "array of rates at once.",
)
def chance_curve(s):
    for rate in (0.0, 0.15, 0.2304, 0.35):
        expect.close(float(s.call("funding_chance", rate, 0.15, 0.03)), chance(rate, 0.15, 0.03), kind="closed_form",
                     what=f"funding_chance({rate}, 0.15, 0.03)")
    got = s.call("funding_chance", np.array([0.05, 0.15, 0.25]), 0.15, 0.03)
    expect.true(isinstance(got, np.ndarray) and got.shape == (3,), f"`funding_chance(np.array([0.05, 0.15, 0.25]), 0.15, 0.03)` gave {short(got)}.")


@check(
    "objective and objective_slope: U and its exact derivative",
    concept="calc.chain_rule",
    feedback="U(s) = p(s) - lambda s. The chain rule through the logistic gives p'(s) = p(1 - p)/w, so "
    "U'(s) = p(1 - p)/w - lambda. Both are compared with an exact reference to one part in a billion.",
)
def slope(s):
    for rate in (0.03, 0.15, 0.27):
        expect.close(float(s.call("objective", rate, 0.15, 0.03, 2.0)), u(rate, 0.15, 0.03, 2.0), kind="closed_form",
                     what=f"objective({rate}, 0.15, 0.03, 2.0)")
        expect.close(float(s.call("objective_slope", rate, 0.15, 0.03, 2.0)), slope_by_complex_step(rate, 0.15, 0.03, 2.0),
                     kind="closed_form", what=f"objective_slope({rate}, 0.15, 0.03, 2.0)")


@check(
    "stationary_rates: the Abiodun family's two stationary points, classified",
    concept="calc.stationary_points",
    feedback="U'(s) = 0 where p(1 - p) = lambda w, a quadratic in p with two solutions when lambda w < 1/4. The one with "
    "p below one half is a local minimum (U'' > 0 there), the other a local maximum. Turn each p back into a rate with "
    "s = s50 + w ln(p / (1 - p)).",
)
def family_points(s):
    expect_points(s, (0.15, 0.03, 2.0))


@check(
    "stationary_rates: none when the trade-off is too steep, or zero",
    category="edge",
    concept="calc.stationary_points",
    feedback="p(1 - p) is at most 1/4, so U'(s) = p(1 - p)/w - lambda is never zero when lambda w > 1/4: U falls "
    "everywhere. With lambda = 0 the slope is always positive. Either way, return an empty list.",
)
def none_at_all(s):
    expect.equal(s.call("stationary_rates", 0.15, 0.03, 10.0), [], what="stationary_rates(0.15, 0.03, 10.0)")
    expect.equal(s.call("stationary_rates", 0.15, 0.03, 0.0), [], what="stationary_rates(0.15, 0.03, 0.0)")


@check(
    "Hidden check",
    hidden=True,
    concept="calc.stationary_points",
    feedback="A hidden case uses another chance curve and trade-off. Derive the stationary points from the curve's "
    "parameters, not from the Abiodun family's numbers, and classify each by the sign of the second derivative.",
)
def other_curve(s):
    expect_points(s, (0.10, 0.02, 5.0))


@check(
    "best_rate: the family's best rate is the local maximum",
    concept="calc.local_global",
    feedback="Compare U at the local maximum with U at both ends of [0, s_max]. For the Abiodun family the local "
    "maximum, near 0.2304, is far above U(0) and U(0.35).",
)
def family_best(s):
    expect.close(float(s.call("best_rate", 0.15, 0.03, 2.0, 0.35)), ref_best(0.15, 0.03, 2.0, 0.35), kind="numerical",
                 what="best_rate(0.15, 0.03, 2.0, 0.35)")


@check(
    "best_rate: a steeper trade-off puts the best rate at zero",
    concept="calc.local_global",
    feedback="With lambda = 4.5 the local maximum still exists, but U there is negative, below U(0). The global best on "
    "a closed range is the best of all the candidates, ends included.",
)
def steep(s):
    expect.close(float(s.call("best_rate", 0.15, 0.03, 4.5, 0.35)), 0.0, kind="closed_form", what="best_rate(0.15, 0.03, 4.5, 0.35)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.local_global",
    feedback="A hidden case has a range that stops short of the local maximum. A stationary point outside the domain is "
    "not a candidate; the best point is then an end of the range, where the slope is not zero.",
)
def short_range(s):
    expect.close(float(s.call("best_rate", 0.15, 0.03, 2.0, 0.2)), ref_best(0.15, 0.03, 2.0, 0.2), kind="numerical",
                 what="best_rate(... a shorter range ...)")
    expect.close(float(s.call("best_rate", 0.15, 0.03, 0.0, 0.35)), 0.35, kind="closed_form", what="best_rate(..., 0.0, 0.35)")


@check(
    "BEST_RATE, WORST_RATE and CHANCE_ONLY_RATE",
    concept="calc.objective_design",
    feedback="BEST_RATE is best_rate for the family; WORST_RATE the local minimum between 0 and it; CHANCE_ONLY_RATE the "
    "best rate with lambda = 0, when the objective is the chance alone and rises across the whole range.",
)
def constants(s):
    points = ref_stationary(0.15, 0.03, 2.0)
    expect.close(float(s.var("BEST_RATE")), points[1][0], kind="numerical", what="BEST_RATE")
    expect.close(float(s.var("WORST_RATE")), points[0][0], kind="numerical", what="WORST_RATE")
    expect.close(float(s.var("CHANCE_ONLY_RATE")), 0.35, kind="closed_form", what="CHANCE_ONLY_RATE")
