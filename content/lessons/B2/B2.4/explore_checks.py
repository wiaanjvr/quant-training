import numpy as np

from qcheck import check, expect


@check("Twice as many slices")
def e1(s):
    expect.true(s.var("n") == 20, "set `n = 20` and run again")


@check("Simpson's rule on a cubic")
def e2(s):
    expect.close(float(s.var("cubic_area")), 4.0, tol=1e-12, what="cubic_area")


@check("The fundamental theorem, numerically")
def e3(s):
    slope = float(s.var("slope"))
    expect.close(slope, 120_000 * np.exp(-0.2), rel=1e-6, what="slope")


@check("A step and a straight line over the weekend")
def e4(s):
    step, line = float(s.var("step")), float(s.var("line"))
    expect.close(step, (0.040 + 0.040 + 0.041 + 0.041 + 3 * 0.042) / 365, tol=1e-12, what="step")
    expect.true(abs(line - step) > 1e-7, "`line` should be the trapezoid rule over the published points")
