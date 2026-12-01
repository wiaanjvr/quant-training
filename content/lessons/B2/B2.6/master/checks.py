import cmath
import math

import numpy as np
from scipy.optimize import minimize

from qcheck import check, expect, short

CALLAHAN = {"s50": (0.08, 0.15), "width": (0.015, 0.03), "value": (1.0, 1.5), "spill": 0.3, "trade_off": 2.0, "upper": (0.2, 0.3)}
LOW_SCHOOL = {**CALLAHAN, "value": (0.15, 1.5)}        # school fees barely valued: the best point is on an edge
TIGHT = {**CALLAHAN, "upper": (0.12, 0.3)}             # the interior maximum lies outside the box


def ref_u(x, c):
    """U written out directly; works on complex inputs for the complex step."""
    s1, s2 = x
    lg = lambda z, s50, w: 1 / (1 + cmath.exp(-(z - s50) / w))
    return (c["value"][0] * lg(s1, c["s50"][0], c["width"][0]) + c["value"][1] * lg(s2 + c["spill"] * s1, c["s50"][1], c["width"][1])
            - c["trade_off"] * (s1 + s2))


def ref_grad(x, c):
    t = 1e-30
    return np.array([ref_u((complex(x[0], t), x[1]), c).imag / t, ref_u((x[0], complex(x[1], t)), c).imag / t])


def ref_hess(x, c, h=1e-6):
    """Central differences of the exact (complex-step) gradient: accurate to about 1e-9 relative here."""
    rows = []
    for i in range(2):
        e = np.zeros(2)
        e[i] = h
        rows.append((ref_grad(x + e, c) - ref_grad(x - e, c)) / (2 * h))
    return np.array(rows)


def ref_stationary(c):
    """Stationary points from the two one-variable conditions, each confirmed by the complex-step gradient."""
    def levels(value, w, s50, target):
        k = target * w / value
        if not 0 < k < 0.25:
            return []
        return [s50 + w * math.log(p / (1 - p)) for p in ((1 - math.sqrt(1 - 4 * k)) / 2, (1 + math.sqrt(1 - 4 * k)) / 2)]
    found = []
    for s1 in levels(c["value"][0], c["width"][0], c["s50"][0], c["trade_off"] * (1 - c["spill"])):
        for u in levels(c["value"][1], c["width"][1], c["s50"][1], c["trade_off"]):
            x = np.array([s1, u - c["spill"] * s1])
            assert np.linalg.norm(ref_grad(x, c)) < 1e-9
            if 0 <= x[0] <= c["upper"][0] and 0 <= x[1] <= c["upper"][1]:
                eig = np.linalg.eigvalsh(ref_hess(x, c))
                found.append((x, "minimum" if eig.min() > 0 else "maximum" if eig.max() < 0 else "saddle"))
    return found


def ref_best(c):
    """Dense grid, then a bounded local polish from the best few grid points: independent of the candidate method."""
    g1, g2 = np.linspace(0, c["upper"][0], 41), np.linspace(0, c["upper"][1], 61)
    values = np.array([[ref_u((a, b), c).real for b in g2] for a in g1])
    order = np.argsort(values, axis=None)[::-1][:8]
    best = None
    for flat in order:
        i, j = np.unravel_index(flat, values.shape)
        res = minimize(lambda x: -ref_u(x, c).real, [g1[i], g2[j]], jac=lambda x: -ref_grad(x, c), method="L-BFGS-B",
                       bounds=[(0, c["upper"][0]), (0, c["upper"][1])], options={"ftol": 1e-15, "gtol": 1e-12})
        if best is None or -res.fun > best[1]:
            best = (res.x, -res.fun)
    return best


def expect_vector(actual, expected, what, **tol):
    expected = np.asarray(expected, dtype=float)
    expect.true(isinstance(actual, np.ndarray) and actual.shape == expected.shape,
                f"`{what}` should be an array of shape {expected.shape}, but it is {short(actual)}.")
    for index in np.ndindex(expected.shape):
        expect.close(float(actual[index]), float(expected[index]), what=f"{what}{list(index)}", **tol)


def expect_points(s, c, label):
    got = s.call("stationary_points", c)
    want = ref_stationary(c)
    what = f"stationary_points({label})"
    expect.true(isinstance(got, list), f"`{what}` should return a list of (point, kind) pairs, but it returned {short(got)}.")
    expect.true(len(got) == len(want), f"`{what}` found {len(got)} stationary point(s) inside the box; there are {len(want)}.")
    for x, kind in want:
        near = [(p, k) for p, k in got if np.abs(np.asarray(p, dtype=float) - x).max() < 1e-6]
        expect.true(bool(near), f"`{what}` has no point near ({x[0]:.4f}, {x[1]:.4f}), where the gradient is zero.")
        expect.equal(near[0][1], kind, what=f"the kind of the stationary point near ({x[0]:.4f}, {x[1]:.4f})")


def expect_best(s, c, label):
    got = s.call("global_best", c)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`global_best({label})` should return (point, value), but it returned {short(got)}.")
    point, value = ref_best(c)
    expect_vector(np.asarray(got[0], dtype=float), point, f"global_best({label})[0]", tol=1e-6)
    expect.close(float(got[1]), value, kind="numerical", what=f"global_best({label})[1]")


@check(
    "objective and gradient: U and its exact partial derivatives",
    concept="calc.gradient",
    feedback="dU/ds2 = v2 p2'(u) - lambda and dU/ds1 = v1 p1'(s1) + spill v2 p2'(u) - lambda, with p'(x) = p(1 - p)/w "
    "for each logistic curve. The spill carries the retirement curve's slope into the school rate.",
)
def gradient(s):
    for x in (np.array([0.05, 0.1]), np.array([0.137, 0.203]), np.array([0.19, 0.02])):
        expect.close(s.call("objective", x.copy(), dict(CALLAHAN)), ref_u(x, CALLAHAN).real, kind="closed_form",
                     what=f"objective({x.tolist()}, CALLAHAN)")
        expect_vector(s.call("gradient", x.copy(), dict(CALLAHAN)), ref_grad(x, CALLAHAN), f"gradient({x.tolist()}, CALLAHAN)",
                      kind="closed_form", tol=1e-9)


@check(
    "hessian: exact, symmetric, with the cross term",
    concept="calc.hessian",
    feedback="Differentiate each partial derivative again: v p(1 - p)(1 - 2p)/w^2 is each curve's second derivative. The "
    "retirement curve depends on s1 through u = s2 + spill s1, so it contributes spill^2 times its curvature to the "
    "(s1, s1) entry and spill times it to the cross partial.",
)
def hessian(s):
    for x in (np.array([0.05, 0.1]), np.array([0.137, 0.203])):
        got = s.call("hessian", x.copy(), dict(CALLAHAN))
        expect_vector(got, ref_hess(x, CALLAHAN), f"hessian({x.tolist()}, CALLAHAN)", rel=1e-6, tol=1e-6)


@check(
    "stationary_points: the Callahans' four, classified",
    concept="calc.stationary_points",
    feedback="Setting dU/ds2 = 0 fixes u at one of two levels; dU/ds1 = 0 then reads v1 p1'(s1) = lambda (1 - spill), "
    "with two roots. Each of the four pairs is a stationary point once s2 = u - spill s1; the Hessian's eigenvalues "
    "make one a maximum, one a minimum and two saddles.",
)
def four(s):
    expect_points(s, dict(CALLAHAN), "CALLAHAN")


@check(
    "global_best: the Callahans' best plan",
    concept="calc.local_global",
    feedback="Compare the interior maximum with the best point of every edge and every corner. For the Callahans the "
    "interior maximum, about (0.137, 0.203), wins; your point and value must be precise, not read from a grid.",
)
def best(s):
    expect_best(s, dict(CALLAHAN), "CALLAHAN")


@check(
    "CALLAHAN_BEST and SCIPY_POINT agree on the optimality conditions",
    category="numerical",
    concept="ds.scipy_optimize",
    feedback="Maximise U by minimising -U with `minimize`, starting at [0.1, 0.2] and passing the negative of your exact "
    "gradient as `jac`. Its point should have a gradient close to zero and the same value of U as your global best, "
    "although its digits differ slightly from the exact optimum.",
)
def scipy_point(s):
    point, value = ref_best(CALLAHAN)
    found = s.var("CALLAHAN_BEST")
    expect.close(float(found[1]), value, kind="numerical", what="CALLAHAN_BEST[1]")
    x = np.asarray(s.var("SCIPY_POINT"), dtype=float)
    expect.true(x.shape == (2,), f"`SCIPY_POINT` should be the point minimize returned, shape (2,), but it is {short(x)}.")
    expect.true(bool(np.all(np.isfinite(x))) and np.abs(x).max() < 1,
                f"`SCIPY_POINT` is {short(x)}, nowhere near the box. Start at [0.1, 0.2] and minimise the negative of U.")
    expect.true(np.linalg.norm(ref_grad(x, CALLAHAN)) < 1e-4, f"The gradient at SCIPY_POINT, {short(ref_grad(x, CALLAHAN))}, is not close to zero.")
    expect.close(ref_u(x, CALLAHAN).real, value, tol=1e-8, what="U(SCIPY_POINT)")


@check(
    "Hidden check",
    hidden=True,
    concept="calc.local_global",
    feedback="A hidden family values one goal so little that funding it is not worth its cost: the best plan is on an "
    "edge of the box, where the gradient is not zero. The interior maximum is only a local one there.",
)
def edge_wins(s):
    expect_best(s, dict(LOW_SCHOOL), "another family")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.stationary_points",
    feedback="A hidden case has a smaller box that cuts off part of the surface. Only stationary points inside the box "
    "count, and the best plan can then sit on an edge partway along it, at the best point of that edge.",
)
def tight_box(s):
    expect_points(s, dict(TIGHT), "a smaller box")
    expect_best(s, dict(TIGHT), "a smaller box")
