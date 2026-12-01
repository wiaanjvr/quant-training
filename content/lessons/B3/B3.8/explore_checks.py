import numpy as np

from qcheck import check, expect


@check("n raised to 100,000")
def e1(s):
    expect.true(int(s.var("n")) >= 100_000, "Set `n = 100_000`.")


@check("se from the draws")
def e2(s):
    d = np.asarray(s.var("draws"), dtype=float)
    expect.close(s.var("se"), float(d.std(ddof=1) / np.sqrt(len(d))), tol=1e-12, what="se")


@check("Pareto draws")
def e3(s):
    d = np.asarray(s.var("draws"), dtype=float)
    expect.true("pareto" in s.source and d.min() >= 1.0, "Set `draws = 1 + rng.pareto(1.5, n)`.")


@check("Cauchy draws")
def e4(s):
    expect.true("standard_cauchy" in s.source and s.has("draws"), "Set `draws = rng.standard_cauchy(n)`.")
