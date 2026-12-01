import numpy as np

from qcheck import check, expect, short

VOL = np.array([0.16, 0.06, 0.15, 0.19])
M = np.array([0.045, 0.006, 0.012, 0.04])
LAM = 3.0
RESEARCH = np.outer(VOL, VOL) * np.array([[1.0, 0.2, 0.0, 0.6], [0.2, 1.0, 0.1, 0.2], [0.0, 0.1, 1.0, 0.05], [0.6, 0.2, 0.05, 1.0]])
NALEDI = np.outer(VOL, VOL) * np.array([[1.0, 0.2, 0.0, 0.9], [0.2, 1.0, 0.1, -0.3], [0.0, 0.1, 1.0, 0.05], [0.9, -0.3, 0.05, 1.0]])
RUN_A = np.array([-0.414371, 1.546725, 0.063506, 0.827419])
RUN_B = np.array([-0.968193, 2.224727, 0.007148, 1.307438])
# Two share classes of one equity fund: identical rows, identical expected returns. Convex but flat.
V2 = np.array([0.16, 0.16, 0.06, 0.15])
TWINS = np.outer(V2, V2) * np.array([[1.0, 1.0, 0.2, 0.0], [1.0, 1.0, 0.2, 0.0], [0.2, 0.2, 1.0, 0.1], [0.0, 0.0, 0.1, 1.0]])
M2 = np.array([0.045, 0.045, 0.006, 0.012])


def ref_best(m, cov):
    return np.linalg.solve(cov, m / LAM)


def twins_runs():
    reduced = ref_best(M2[1:], TWINS[1:, 1:])           # the optimum with one share class
    a = np.array([0.0, *reduced])
    b = np.array([reduced[0] * 0.7, reduced[0] * 0.3, reduced[1], reduced[2]])
    return a, b


@check(
    "utility and utility_gradient",
    concept="calc.convex_sets_functions",
    feedback="U = w'm - (lambda / 2) w' cov w (`w @ m - lam / 2 * w @ cov @ w`); its gradient is m - lambda cov w.",
)
def utility(s):
    w = np.array([0.4, 0.2, 0.15, 0.1])
    expect.close(s.call("utility", w.copy(), M.copy(), RESEARCH.copy(), LAM), float(w @ M - LAM / 2 * w @ RESEARCH @ w), kind="closed_form",
                 what="utility(w, M, research_cov, 3.0)")
    got = s.call("utility_gradient", w.copy(), M.copy(), RESEARCH.copy(), LAM)
    want = M - LAM * RESEARCH @ w
    expect.true(isinstance(got, np.ndarray) and got.shape == (4,), f"`utility_gradient` should return an array of four partials, but it returned {short(got)}.")
    for i in range(4):
        expect.close(float(got[i]), float(want[i]), kind="closed_form", what=f"utility_gradient(w, M, research_cov, 3.0)[{i}]")


@check(
    "shape: research's matrix, Naledi's, and a flat one",
    concept="calc.convexity_tests",
    feedback="U's Hessian is -lambda cov, so U is concave exactly when cov is positive semi-definite: every eigenvalue at "
    "least zero. Research's matrix has all eigenvalues positive; Naledi's has a negative one; a matrix with two identical "
    "share classes has a zero eigenvalue.",
)
def shapes(s):
    for cov, want, label in ((RESEARCH, "strictly concave", "research_cov"), (NALEDI, "not concave", "naledi_cov"), (TWINS, "concave", "twins_cov")):
        expect.equal(s.call("shape", cov.copy()), want, what=f"shape({label})")
    expect.equal(s.var("NALEDI_SHAPE"), "not concave", what="NALEDI_SHAPE")


@check(
    "Naledi's two runs",
    concept="calc.local_global",
    feedback="RUN_A has a zero gradient, but with a matrix that is not concave a stationary point is a saddle, not a "
    "maximum. RUN_B's gradient is far from zero. Neither is an optimum: with Naledi's matrix no optimum exists.",
)
def naledi(s):
    for run, want, label in ((RUN_A, "saddle", "RUN_A"), (RUN_B, "not stationary", "RUN_B")):
        expect.equal(s.call("run_verdict", run.copy(), M.copy(), NALEDI.copy(), LAM), want, what=f"run_verdict({label}, M, naledi_cov, 3.0)")
    expect.equal(list(s.var("NALEDI_VERDICTS")), ["saddle", "not stationary"], what="NALEDI_VERDICTS")


@check(
    "lowest_variance_direction and IMPOSSIBLE",
    concept="calc.convexity_tests",
    feedback="The unit vector with the smallest d' cov d is the eigenvector of the smallest eigenvalue, and the "
    "variance along it is that eigenvalue. With Naledi's matrix it is negative: a portfolio that cannot exist.",
)
def impossible(s):
    got = s.call("lowest_variance_direction", NALEDI.copy())
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`lowest_variance_direction` should return (d, variance), but it returned {short(got)}.")
    d, variance = np.asarray(got[0], dtype=float), float(got[1])
    smallest = float(np.linalg.eigvalsh(NALEDI)[0])
    expect.close(variance, smallest, kind="numerical", what="lowest_variance_direction(naledi_cov)[1]")
    expect.close(float(np.linalg.norm(d)), 1.0, kind="numerical", what="the length of d")
    expect.close(float(d @ NALEDI @ d), smallest, kind="numerical", what="d @ naledi_cov @ d")
    expect.close(float(s.var("IMPOSSIBLE")), smallest, kind="numerical", what="IMPOSSIBLE")


@check(
    "RESEARCH_BEST exactly, and SCIPY_BEST by its value and gradient",
    concept="ds.scipy_optimize",
    feedback="With research's matrix U is strictly concave: the solution of cov w = m / lambda is the global maximum. "
    "An optimiser started at RUN_A must reach the same utility, with a gradient close to zero, although its last digits "
    "differ from the exact solution.",
)
def research(s):
    want = ref_best(M, RESEARCH)
    best = np.asarray(s.var("RESEARCH_BEST"), dtype=float)
    expect.true(best.shape == (4,), f"`RESEARCH_BEST` should be four weights, but it is {short(best)}.")
    for i in range(4):
        expect.close(float(best[i]), float(want[i]), kind="closed_form", what=f"RESEARCH_BEST[{i}]")
    x = np.asarray(s.var("SCIPY_BEST"), dtype=float)
    expect.true(x.shape == (4,) and np.all(np.isfinite(x)), f"`SCIPY_BEST` should be the four weights minimize returned, but it is {short(x)}.")
    expect.true(np.linalg.norm(M - LAM * RESEARCH @ x) < 1e-4, "The gradient of U at SCIPY_BEST is not close to zero.")
    expect.close(float(x @ M - LAM / 2 * x @ RESEARCH @ x), float(want @ M - LAM / 2 * want @ RESEARCH @ want), tol=1e-9,
                 what="U(SCIPY_BEST)")


@check(
    "best_portfolio refuses when there is no unique best",
    category="edge",
    concept="calc.convex_sets_functions",
    feedback="Only a strictly concave U has exactly one maximiser. With Naledi's matrix there is none, and with a flat "
    "direction there are infinitely many: raise ValueError rather than return one arbitrary point.",
)
def refuses(s):
    expect.raises(ValueError, s.fn("best_portfolio"), M.copy(), NALEDI.copy(), LAM, what="best_portfolio(M, naledi_cov, 3.0)")
    expect.raises(ValueError, s.fn("best_portfolio"), M2.copy(), TWINS.copy(), LAM, what="best_portfolio(M2, twins_cov, 3.0)")


@check(
    "Hidden check",
    hidden=True,
    concept="calc.local_global",
    feedback="A hidden case uses a valid, strictly concave problem: one run stopped at the maximum and one stopped short "
    "of it. Under concavity a zero gradient is enough for the global optimum, and a run with a clearly non-zero "
    "gradient has not finished.",
)
def concave_runs(s):
    best = ref_best(M, RESEARCH)
    early = best + np.array([0.02, -0.03, 0.0, 0.01])
    for run, want in ((best, "optimal"), (early, "not stationary")):
        expect.equal(s.call("run_verdict", run.copy(), M.copy(), RESEARCH.copy(), LAM), want, what="run_verdict(a run, ...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.convex_sets_functions",
    feedback="A hidden case has two share classes of the same fund, so the utility is concave but flat along the line "
    "that swaps one for the other. Two runs with different splits and zero gradients are then both optimal: a different "
    "answer is not a wrong answer when the problem is convex.",
)
def twins(s):
    a, b = twins_runs()
    for run in (a, b):
        expect.equal(s.call("run_verdict", run.copy(), M2.copy(), TWINS.copy(), LAM), "optimal", what="run_verdict(a run, two share classes)")
