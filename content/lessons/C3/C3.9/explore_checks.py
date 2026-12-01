import numpy as np

from qcheck import check, expect


@check("The seed changed and the simulation rerun")
def e1(s):
    expect.true(s.var("seed") != 20261201, "seed should be a different number")


@check("se_mean is the standard error of the simulated mean")
def e2(s):
    values = np.asarray(s.var("values"), dtype=float)
    expect.close(s.var("se_mean"), values.std(ddof=1) / np.sqrt(len(values)), rel=1e-6, what="se_mean")


@check("rho set to 0.6")
def e3(s):
    expect.close(s.var("rho"), 0.6, tol=1e-12, what="rho")
