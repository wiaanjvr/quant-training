import numpy as np

from qcheck import check, expect


@check("Every portfolio solved in one call, and timed")
def e1(s):
    W_solve = np.asarray(s.var("W_solve"), dtype=float)
    expect.true(W_solve.shape == s.var("W_dev").shape and np.allclose(W_solve, s.var("W_dev")),
                "`W_solve` should be `np.linalg.solve(A, B.T).T`.")
    expect.true(float(s.var("speedup")) > 1.0, "`speedup` should be Dev's time divided by the single solve's time.")


@check("The two answers compared")
def e2(s):
    expected = float(np.abs(s.var("W_dev") - s.var("W_solve")).max())
    expect.true(abs(float(s.var("gap")) - expected) < 1e-20, "`gap` should be `np.abs(W_dev - W_solve).max()`.")


@check("Tobias's regression matrix factorised")
def e3(s):
    Q, R = np.asarray(s.var("Q")), np.asarray(s.var("R"))
    X = s.var("X")
    expect.true(Q.shape == X.shape and R.shape == (3, 3) and np.allclose(Q @ R, X), "`Q, R` should be `np.linalg.qr(X)`.")
    expect.true(abs(float(s.var("ortho")) - float(np.abs(Q.T @ Q - np.eye(3)).max())) < 1e-20,
                "`ortho` should be `np.abs(Q.T @ Q - np.eye(3)).max()`.")


@check("The Meridian fund added to the drivers")
def e4(s):
    X2 = np.asarray(s.var("X2"), dtype=float)
    expect.true(X2.shape == (s.var("X").shape[0], 4), "`X2` should be `X` with MWEF's returns as a fourth column.")
