import numpy as np

from qcheck import check, expect

CORR = np.array([[1.0, -0.2, 0.1], [-0.2, 1.0, 0.3], [0.1, 0.3, 1.0]])
VOLS = np.array([0.16, 0.07, 0.15])
W = np.array([0.5, 0.3, 0.2])


def reference(w, vols, corr):
    n = len(w)
    return float(np.sqrt(sum(w[i] * w[j] * corr[i, j] * vols[i] * vols[j] for i in range(n) for j in range(n))))


@check(
    "Three funds from their factsheets",
    concept="la.quadratic_forms",
    feedback="Build the covariance matrix, entry [i, j] = corr[i, j] x vols[i] x vols[j], then take the square "
    "root of w' Sigma w. Multiplying the correlation matrix by the weights alone leaves out the volatilities.",
)
def three(s):
    expect.close(s.call("portfolio_volatility", W, VOLS, CORR), reference(W, VOLS, CORR), kind="closed_form",
                 what="portfolio_volatility(weights, vols, corr)")


@check(
    "Perfect correlation gives the weighted average; none gives less",
    concept="la.correlation_matrix",
    feedback="With every correlation at 1 the covariance matrix is the outer product of the volatilities and the "
    "answer is the weighted average of the volatilities. With no correlation only the diagonal is left.",
)
def ends(s):
    ones = np.ones((3, 3))
    expect.close(s.call("portfolio_volatility", W, VOLS, ones), float(W @ VOLS), kind="closed_form",
                 what="portfolio_volatility(weights, vols, all correlations 1)")
    expect.close(s.call("portfolio_volatility", W, VOLS, np.eye(3)), float(np.sqrt(((W * VOLS) ** 2).sum())),
                 kind="closed_form", what="portfolio_volatility(weights, vols, identity)")


@check(
    "A matrix without ones on its diagonal is refused",
    category="edge",
    concept="la.correlation_matrix",
    feedback="A covariance matrix passed where a correlation matrix belongs has variances, not ones, on its "
    "diagonal. Check `np.diag(corr)` against 1 and raise `ValueError` rather than computing a meaningless "
    "number.",
)
def refused(s):
    covariance = CORR * np.outer(VOLS, VOLS)
    expect.raises(ValueError, s.fn("portfolio_volatility"), W, VOLS, covariance, what="portfolio_volatility(weights, vols, a covariance matrix)")
