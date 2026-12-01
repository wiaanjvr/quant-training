import numpy as np

from qcheck import check, expect


@check("The near-copy trio solved")
def e1(s):
    expect.true(s.var("third") == "RBF" and np.abs(s.var("weights")).max() > 5, "Set `third = \"RBF\"` and run.")


@check("One factsheet entry nudged by a tenth of a point")
def e2(s):
    bumped, A, weights, target = s.var("bumped"), s.var("A"), s.var("weights"), s.var("target")
    moved = s.var("moved")
    expect.true(
        isinstance(bumped, np.ndarray) and bumped.shape == A.shape and abs(float(bumped[0, 2] - A[0, 2]) - 0.001) < 1e-12,
        "`bumped` should be a copy of `A` with 0.001 added to `bumped[0, 2]`.",
    )
    expected = float(np.abs(np.linalg.solve(bumped, target) - weights).max())
    expect.true(abs(float(moved) - expected) <= 1e-9 * max(1.0, expected), "`moved` should be the largest change in any weight.")


@check("Two identical share classes")
def e3(s):
    expect.true(s.has("third") and s.var("third") == "OBI", "Set `third = \"OBI\"` and run.")


@check("Solve against invert on the Hilbert matrix")
def e4(s):
    res_solve, res_inv = s.var("res_solve"), s.var("res_inv")
    expect.true(float(res_solve) < 1e-12 and float(res_inv) > float(res_solve), "Compute both residuals as described.")
