import numpy as np

from qcheck import check, expect


@check("The singular values and the weakest direction")
def e1(s):
    sv = np.asarray(s.var("s"), dtype=float)
    expect.true(sv.shape == (5,) and np.allclose(sv, np.linalg.svd(s.var("Fc"), compute_uv=False)),
                "`s` should be the singular values from `np.linalg.svd(Fc, full_matrices=False)`.")


@check("Eigenvalues of the covariance against squared singular values")
def e2(s):
    eig = np.asarray(s.var("eig"), dtype=float)
    Fc = s.var("Fc")
    expect.true(eig.shape == (5,) and np.allclose(eig, np.linalg.eigvalsh(np.cov(Fc, rowvar=False))[::-1]),
                "`eig` should be `np.linalg.eigvalsh(np.cov(Fc, rowvar=False))[::-1]`.")


@check("The truncated regression")
def e3(s):
    beta = np.asarray(s.var("beta_trunc"), dtype=float)
    expect.true(beta.shape == (5,) and abs(beta[0] - beta[1]) < 0.01,
                "`beta_trunc` should be `np.linalg.pinv(Fc, rcond=0.05) @ yc`.")


@check("The share kept by the rank-4 approximation")
def e4(s):
    sv = np.linalg.svd(s.var("Fc"), compute_uv=False)
    expect.true(abs(float(s.var("kept")) - float((sv[:4] ** 2).sum() / (sv**2).sum())) < 1e-12,
                "`kept` should be `(s[:4] ** 2).sum() / (s ** 2).sum()`.")
