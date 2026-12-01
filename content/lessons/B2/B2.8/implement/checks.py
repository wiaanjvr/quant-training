import math

import numpy as np

from qcheck import check, expect, short

COV = np.array([[0.0256, 0.00192, 0.0, 0.01824],
                [0.00192, 0.0036, 0.0009, 0.00228],
                [0.0, 0.0009, 0.0225, 0.001425],
                [0.01824, 0.00228, 0.001425, 0.0361]])          # research's covariance: PSD
STITCHED = COV.copy()
STITCHED[0, 3] = STITCHED[3, 0] = 0.9 * 0.16 * 0.19
STITCHED[1, 3] = STITCHED[3, 1] = -0.3 * 0.06 * 0.19


@check(
    "chord_gap: numbers and points",
    concept="calc.convex_sets_functions",
    feedback="The chord's height at theta is theta f(x) + (1 - theta) f(y); subtract the graph's height at the same "
    "point, f(theta x + (1 - theta) y). For x^2 between 1 and 3 at theta 0.5 that is 5 - 4 = 1.",
)
def gap(s):
    expect.close(float(s.call("chord_gap", lambda x: x**2, 1.0, 3.0, 0.5)), 1.0, kind="closed_form", what="chord_gap(x**2, 1, 3, 0.5)")
    expect.close(float(s.call("chord_gap", lambda x: 2 * x + 1, -4.0, 7.0, 0.3)), 0.0, tol=1e-12, what="chord_gap(2x + 1, -4, 7, 0.3)")
    f = lambda w: float(w @ COV @ w)
    x, y = np.array([0.4, 0.2, 0.1, 0.3]), np.array([0.1, 0.6, 0.2, 0.1])
    want = 0.25 * f(x) + 0.75 * f(y) - f(0.25 * x + 0.75 * y)
    expect.close(float(s.call("chord_gap", f, x, y, 0.25)), want, kind="closed_form", what="chord_gap(variance, x, y, 0.25)")


@check(
    "chord_search: a counterexample for x^3, none for convex functions",
    concept="calc.convexity_tests",
    feedback="Draw both ends of each chord uniformly between low and high, and theta uniformly on [0, 1], all from `rng`; "
    "return the smallest gap. For x^3 on [-1, 1] some chords dip below the graph (negative gap); for x^2 or for "
    "portfolio variance none can.",
)
def search(s):
    found = s.call("chord_search", lambda x: x**3, -1.0, 1.0, 2000, np.random.default_rng(20261201))
    expect.true(float(found) < -0.1, f"`chord_search(x**3, -1, 1, 2000, rng)` returned {short(found)}; x^3 has chords well below its graph on [-1, 1].")
    found = s.call("chord_search", lambda x: x**2, -1.0, 1.0, 2000, np.random.default_rng(20261201))
    expect.true(float(found) >= -1e-12, f"`chord_search(x**2, -1, 1, 2000, rng)` returned {short(found)}, but x^2 is convex.")


@check(
    "chord_search: points in several dimensions",
    concept="calc.convexity_tests",
    feedback="With array bounds, each end of a chord is a point with one coordinate per entry of low and high. Portfolio "
    "variance with research's covariance is convex; with Naledi's stitched matrix some chord dips below it.",
)
def search_vectors(s):
    low, high = np.full(4, -1.0), np.full(4, 1.0)
    # w' cov w for one point, or for each row of a batch of points, so that a vectorised search works too.
    variance = lambda cov: (lambda w: np.einsum("...i,ij,...j->...", w, cov, w))
    ok = s.call("chord_search", variance(COV), low, high, 3000, np.random.default_rng(1))
    expect.true(float(ok) >= -1e-12, f"`chord_search(variance with research's matrix, ...)` returned {short(ok)}, but that variance is convex.")
    bad = s.call("chord_search", variance(STITCHED), low, high, 3000, np.random.default_rng(1))
    expect.true(float(bad) < 0, f"`chord_search(variance with the stitched matrix, ...)` returned {short(bad)}; that matrix has a negative eigenvalue.")


@check(
    "chord_search reproduces from rng and draws only from it",
    concept="ds.numpy_random",
    feedback="Take every random number from the `rng` argument: the same seed must give the same result, another seed a "
    "different one. `np.random.uniform` uses hidden global state.",
)
def reproducible(s):
    expect.true(not s.uses_global_random(within="chord_search"), "`chord_search` draws from NumPy's global random state instead of `rng`.")
    s.expect_reproducible("chord_search", lambda x: math.sin(x) if np.ndim(x) == 0 else np.sin(x), 0.0, 6.0, 50)


@check(
    "curvature_verdict: the four cases",
    concept="calc.convexity_tests",
    feedback="Use the eigenvalues: none below -tol (and some above tol) is convex; none above tol (and some below -tol) "
    "is concave; all within tol of zero is linear; both signs is neither. The diagonal alone does not decide it.",
)
def verdicts(s):
    cases = [
        (2 * COV, "convex"), (-3 * COV, "concave"), (np.zeros((3, 3)), "linear"),
        (np.array([[0.04, 0.05], [0.05, 0.04]]), "neither"), (2 * STITCHED, "neither"),
        (np.array([[1.0, 1.0], [1.0, 1.0]]), "convex"),
    ]
    for matrix, want in cases:
        expect.equal(s.call("curvature_verdict", matrix), want, what=f"curvature_verdict({np.round(matrix, 5).tolist()})")


@check(
    "curvature_verdict respects tol",
    category="edge",
    concept="calc.convexity_tests",
    feedback="Eigenvalues within tol of zero count as zero: a matrix whose eigenvalues are 2 and -1e-13 is convex at the "
    "default tolerance, because -1e-13 is rounding, not curvature.",
)
def tolerance(s):
    expect.equal(s.call("curvature_verdict", np.diag([2.0, -1e-13])), "convex", what="curvature_verdict(diag(2, -1e-13))")
    expect.equal(s.call("curvature_verdict", np.diag([2.0, -1e-6]), tol=1e-5), "convex", what="curvature_verdict(diag(2, -1e-6), tol=1e-5)")
    expect.equal(s.call("curvature_verdict", np.diag([2.0, -1e-6])), "neither", what="curvature_verdict(diag(2, -1e-6))")


@check(
    "jensen_gap: variance for x^2, drag for the log",
    concept="calc.jensen",
    feedback="The average of f minus f of the average. For f = x^2 and equal weights this is the mean of the squares "
    "minus the square of the mean: the variance with ddof=0. For log1p of +50% and -50% it is ln(0.75)/2, negative "
    "because the log is concave.",
)
def jensen(s):
    values = np.array([0.12, -0.05, 0.08, 0.20])
    expect.close(s.call("jensen_gap", lambda x: x**2, values, np.full(4, 0.25)), float(values.var()), kind="closed_form",
                 what="jensen_gap(x**2, values, equal weights)")
    expect.close(s.call("jensen_gap", np.log1p, np.array([0.5, -0.5]), np.array([0.5, 0.5])), math.log(0.75) / 2, kind="closed_form",
                 what="jensen_gap(np.log1p, [0.5, -0.5], [0.5, 0.5])")
    w = np.array([0.4, 0.15, 0.35, 0.1])
    want = float((w * np.exp(values)).sum() - math.exp((w * values).sum()))
    expect.close(s.call("jensen_gap", np.exp, values, w), want, kind="closed_form", what="jensen_gap(np.exp, values, [0.4, 0.15, 0.35, 0.1])")


@check(
    "jensen_gap refuses weights that are not a mixture",
    category="edge",
    concept="calc.jensen",
    feedback="Jensen's inequality needs weights that are non-negative and add up to one. Raise ValueError otherwise; with "
    "a short position, the gap can take either sign.",
)
def weights(s):
    expect.raises(ValueError, s.fn("jensen_gap"), np.exp, np.array([0.1, 0.2]), np.array([0.7, 0.4]), what="jensen_gap(np.exp, [0.1, 0.2], [0.7, 0.4])")
    expect.raises(ValueError, s.fn("jensen_gap"), np.exp, np.array([0.1, 0.2]), np.array([1.3, -0.3]), what="jensen_gap(np.exp, [0.1, 0.2], [1.3, -0.3])")
