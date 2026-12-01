import math

import numpy as np

from qcheck import check, expect, short

f = lambda x: 3 * x**4 - 4 * x**3 - 12 * x**2 + 5
df = lambda x: 12 * x**3 - 12 * x**2 - 24 * x        # 12 x (x - 2)(x + 1): roots -1, 0 and 2


def expect_roots(got, want, what):
    expect.true(isinstance(got, list), f"`{what}` should return a list, but it returned {short(got)}.")
    expect.true(len(got) == len(want), f"`{what}` found {len(got)} point(s), {short(got)}; there are {len(want)}.")
    expect.true(all(got[i] <= got[i + 1] for i in range(len(got) - 1)), f"`{what}` should be sorted, but it is {short(got)}.")
    for i, (g, w) in enumerate(zip(got, want)):
        expect.close(g, w, kind="numerical", what=f"{what}[{i}]")


@check(
    "stationary_points: the quartic's three stationary points",
    concept="calc.stationary_points",
    feedback="Evaluate the derivative on n + 1 equally spaced points from a to b, and wherever two neighbours have "
    "opposite signs, let `brentq` find the root between them. 12x^3 - 12x^2 - 24x = 12x(x - 2)(x + 1) is zero at -1, 0 and 2.",
)
def quartic(s):
    expect_roots(s.call("stationary_points", df, -2.13, 3.07, 1000), [-1.0, 0.0, 2.0], "stationary_points(df, -2.13, 3.07, 1000)")


@check(
    "stationary_points: a slope that never changes sign has none",
    category="edge",
    concept="calc.stationary_points",
    feedback="Return an empty list when the derivative keeps one sign. A derivative such as 3x^2 touches zero at 0 "
    "without changing sign: x^3 has no maximum or minimum there, and the brief asks only for sign changes.",
)
def no_change(s):
    expect.equal(s.call("stationary_points", np.exp, -1.0, 2.0, 50), [], what="stationary_points(np.exp, -1.0, 2.0, 50)")
    expect.equal(s.call("stationary_points", lambda x: 3 * x**2, -1.03, 2.01, 100), [],
                 what="stationary_points(lambda x: 3 * x**2, -1.03, 2.01, 100)")


@check(
    "stationary_points: a slope with many roots, on a coarse grid",
    concept="calc.stationary_points",
    feedback="Each sub-interval with a sign change holds a root; refine every one with `brentq`, not only the first. "
    "cos(x) changes sign at every odd multiple of pi/2.",
)
def many(s):
    want = [k * math.pi / 2 for k in (1, 3, 5, 7)]
    expect_roots(s.call("stationary_points", np.cos, 0.1, 12.2, 40), want, "stationary_points(np.cos, 0.1, 12.2, 40)")


@check(
    "classify: second derivatives",
    concept="calc.stationary_points",
    feedback="A positive second derivative means the curve bends up, a local minimum; negative, a local maximum. "
    "Within `tol` of zero the test says nothing: x^3 and x^4 both have a zero second derivative at 0.",
)
def numbers(s):
    for value, want in [(2.0, "minimum"), (-0.5, "maximum"), (0.0, "inconclusive"), (1e-12, "inconclusive")]:
        expect.equal(s.call("classify", value), want, what=f"classify({value})")
    expect.equal(s.call("classify", 3e-6, tol=1e-5), "inconclusive", what="classify(3e-6, tol=1e-5)")


@check(
    "classify: Hessians, by the signs of their eigenvalues",
    concept="calc.hessian",
    feedback="Use `np.linalg.eigvalsh` on the Hessian. All eigenvalues positive: a minimum; all negative: a maximum; "
    "both signs: a saddle; a zero eigenvalue with the rest of one sign: inconclusive. Positive diagonal entries are "
    "not enough: [[2, 3], [3, 2]] curves down along (1, -1).",
)
def matrices(s):
    cases = [
        (np.array([[2.0, 0.5], [0.5, 3.0]]), "minimum"),
        (np.array([[-2.0, 1.0], [1.0, -3.0]]), "maximum"),
        (np.array([[2.0, 3.0], [3.0, 2.0]]), "saddle"),
        (np.array([[1.0, 1.0], [1.0, 1.0]]), "inconclusive"),
        (np.array([[4.0, 1.0, 0.0], [1.0, 3.0, 1.0], [0.0, 1.0, -0.5]]), "saddle"),
    ]
    for matrix, want in cases:
        expect.equal(s.call("classify", matrix), want, what=f"classify(np.array({matrix.tolist()}))")


@check(
    "best_on_interval: the minimum is at a stationary point",
    concept="calc.local_global",
    feedback="Compare f at every candidate: both ends and every stationary point. The quartic has local minima at -1 "
    "(value 0) and 2 (value -27); only one is the global minimum.",
)
def minimum(s):
    got = s.call("best_on_interval", f, df, -2.13, 3.07, 1000, "min")
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`best_on_interval(...)` should return a tuple (x, f(x)), but it returned {short(got)}.")
    expect.close(got[0], 2.0, kind="numerical", what="best_on_interval(f, df, -2.13, 3.07, 1000, 'min')[0]")
    expect.close(got[1], -27.0, kind="numerical", what="best_on_interval(f, df, -2.13, 3.07, 1000, 'min')[1]")


@check(
    "best_on_interval: the maximum is at an end",
    concept="calc.local_global",
    feedback="The quartic's only local maximum is at 0, with value 5, but the function is far larger at the ends of the "
    "interval, where its derivative is not zero. The ends are candidates too.",
)
def maximum(s):
    got = s.call("best_on_interval", f, df, -2.13, 3.07, 1000, "max")
    expect.close(got[0], -2.13, kind="closed_form", what="best_on_interval(f, df, -2.13, 3.07, 1000, 'max')[0]")
    expect.close(got[1], f(-2.13), kind="closed_form", what="best_on_interval(f, df, -2.13, 3.07, 1000, 'max')[1]")


@check(
    "best_on_interval: a monotone function, and an unknown goal",
    category="edge",
    concept="calc.local_global",
    feedback="With no stationary points, the ends are the only candidates. Any goal other than 'min' or 'max' should "
    "raise ValueError rather than guess.",
)
def monotone(s):
    got = s.call("best_on_interval", np.exp, np.exp, -1.0, 2.0, 50, "min")
    expect.close(got[0], -1.0, kind="closed_form", what="best_on_interval(np.exp, np.exp, -1.0, 2.0, 50, 'min')[0]")
    expect.raises(ValueError, s.fn("best_on_interval"), f, df, -2.13, 3.07, 1000, "best",
                  what="best_on_interval(f, df, -2.13, 3.07, 1000, 'best')")


@check(
    "Stationary points and classify agree on the quartic",
    category="numerical",
    concept="calc.second_derivative",
    feedback="At -1 and 2 the second derivative 36x^2 - 24x - 24 is positive (local minima), at 0 it is -24 (a local "
    "maximum). Each point you find should be accurate enough that the derivative there is essentially zero.",
)
def agree(s):
    d2f = lambda x: 36 * x**2 - 24 * x - 24
    points = s.call("stationary_points", df, -2.13, 3.07, 1000)
    kinds = [s.call("classify", d2f(x)) for x in points]
    expect.equal(kinds, ["minimum", "maximum", "minimum"], what="[classify(d2f(x)) for x in stationary_points(df, -2.13, 3.07, 1000)]")
    for x in points:
        expect.true(abs(df(x)) < 1e-8, f"df({x!r}) is {df(x)!r}: the point is not a root to the precision brentq gives.")
