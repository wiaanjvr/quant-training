import numpy as np

from qcheck import check, expect


@check("A chord below the graph")
def e1(s):
    f = s.var("f")
    expect.true(abs(float(f(-0.5)) + 0.125) < 1e-12 and float(s.var("worst")) < 0, "Set `f = lambda x: x**3` and run again.")


@check("The stitched matrix's eigenvalues")
def e2(s):
    eigs = np.asarray(s.var("eigs"), dtype=float)
    expect.true(eigs.shape == (4,) and eigs.min() < 0, "`eigs` should be `np.linalg.eigvalsh(stitched)`.")


@check("A portfolio with negative variance")
def e3(s):
    expect.true(float(s.var("neg")) < 0, "`neg` should be `d @ cov_stitched @ d` for the eigenvector `d` of the smallest eigenvalue.")


@check("Up fifty, down fifty")
def e4(s):
    path = np.asarray(s.var("path"), dtype=float)
    expect.true(path.shape == (2,) and np.allclose(path, [0.5, -0.5]), "Set `path = np.array([0.5, -0.5])`.")
