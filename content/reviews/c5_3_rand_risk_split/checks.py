import numpy as np

from qcheck import check, expect

CORR = [[1, 0.3, -0.2], [0.3, 1, 0.1], [-0.2, 0.1, 1]]


def reference(weights, vols, corr):
    """Independent: shares from a finite-difference Euler split of the volatility."""
    w = np.array(weights, float)
    S = np.array(corr, float) * np.outer(vols, vols)
    vol = lambda x: np.sqrt(x @ S @ x)  # noqa: E731
    h = 1e-7
    mrc = np.array([(vol(w + h * e) - vol(w - h * e)) / (2 * h) for e in np.eye(len(w))])
    return list(w * mrc / vol(w))


@check("Lerato's client", concept="opt.risk_contributions",
       feedback="Covariance from correlations: Sigma_ij = corr_ij vol_i vol_j. The share is w_i (Sigma w)_i / (w' Sigma w).")
def client(s):
    expect.seq_close(s.call("risk_shares", [0.5, 0.3, 0.2], [0.18, 0.07, 0.14], CORR),
                     reference([0.5, 0.3, 0.2], [0.18, 0.07, 0.14], CORR), tol=1e-6, what="risk_shares(client)")


@check("The shares sum to one", concept="opt.risk_contributions",
       feedback="Euler's split is exact: the contributions add up to the volatility, so the shares add up to one.")
def sums(s):
    got = s.call("risk_shares", [0.2, 0.5, 0.3], [0.25, 0.05, 0.10], CORR)
    expect.close(float(sum(got)), 1.0, tol=1e-9, what="sum(risk_shares(...))")


@check("A hedge has a negative share", category="edge", concept="opt.risk_contributions",
       feedback="Do not clip or take absolute values: a holding whose covariance with the portfolio is negative lowers its "
       "volatility, and its share is below zero.")
def hedge(s):
    corr = [[1, -0.8], [-0.8, 1]]
    expect.seq_close(s.call("risk_shares", [0.8, 0.2], [0.20, 0.10], corr), reference([0.8, 0.2], [0.20, 0.10], corr),
                     tol=1e-6, what="risk_shares([0.8, 0.2], [0.20, 0.10], [[1, -0.8], [-0.8, 1]])")
