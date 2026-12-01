import numpy as np

from qcheck import check, expect


@check("A short position")
def e1(s):
    expect.true(float(s.var("w1")) > 1, "Set `sd1, sd2, rho = 0.10, 0.20, 0.9` and run again.")


@check("The budget's price")
def e2(s):
    expect.true(abs(float(s.var("numeric")) - float(s.var("lam"))) < 1e-8, "`numeric` should be the central difference of `v_star` around 1.")


@check("A binding cap")
def e3(s):
    x = np.asarray(s.var("capped").x, dtype=float)
    expect.true(abs(x.max() - 0.6) < 1e-6, "`capped` should be `solve(0.6)`.")


@check("The cap priced by re-solving")
def e4(s):
    expect.true(abs(float(s.var("slope")) + 0.00584) < 2e-5, "`slope` should be `(solve(0.61).fun - solve(0.59).fun) / 0.02`.")
