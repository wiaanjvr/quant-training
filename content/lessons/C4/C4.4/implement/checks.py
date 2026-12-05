import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

HOLD = pd.read_csv("venter_holdings.csv").set_index("ticker")
RET = pd.read_csv("zar_monthly_closes.csv", parse_dates=["date"]).set_index("date").pct_change().iloc[1:]
COV = RET.cov() * 12


def labelled(matrix, names):
    return pd.DataFrame(matrix, index=names, columns=names)


def bets_by_svd(returns, w):
    """Independent route: the SVD of the centred monthly returns gives the components and their variances."""
    x = returns.to_numpy()
    centred = x - x.mean(axis=0)
    _, s, vt = np.linalg.svd(centred, full_matrices=False)
    lam = s**2 / (len(x) - 1) * 12
    v = w.reindex(returns.columns).to_numpy()
    v = v / v.sum()
    proj = vt @ v
    total = float(np.sum(lam * proj**2))
    shares = lam * proj**2 / total
    return 1 / float(np.sum(shares**2)), shares


@check("Average variance and covariance, by hand", concept="prob.sum_variance",
       feedback="The variances are on the diagonal; every other entry is a covariance between two different assets, and "
       "there are n(n - 1) of them.")
def averages(s):
    cov = labelled([[0.09, 0.02, 0.01], [0.02, 0.04, 0.005], [0.01, 0.005, 0.0625]], ["A", "B", "C"])
    got = s.call("average_variance_covariance", cov)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`average_variance_covariance(cov)` should return a tuple of two "
                f"numbers, but it returned {short(got)}.")
    expect.close(got[0], (0.09 + 0.04 + 0.0625) / 3, kind="closed_form", what="average_variance_covariance(cov)[0]")
    expect.close(got[1], 2 * (0.02 + 0.01 + 0.005) / 6, kind="closed_form", what="average_variance_covariance(cov)[1]")


@check("The diversification curve", concept="port.diversification",
       feedback="For each n: sqrt(average variance / n + (1 - 1/n) x average covariance). At n = 1 it is the root of the "
       "average variance; it falls towards the root of the average covariance.")
def curve(s):
    sizes = [1, 2, 5, 10, 45, 1000]
    got = s.call("diversification_curve", COV, sizes)
    expect.true(isinstance(got, pd.Series) and list(got.index) == sizes,
                f"`diversification_curve(cov, {sizes})` should return a Series indexed by {sizes}; it returned {short(got)}.")
    c = COV.to_numpy()
    var, cv = np.trace(c) / 45, (c.sum() - np.trace(c)) / (45 * 44)
    expect.seq_close(got.to_numpy(), [math.sqrt(var / n + (1 - 1 / n) * cv) for n in sizes], tol=1e-12,
                     what=f"diversification_curve(cov, {sizes})")


@check("For every asset held equally, the curve is the portfolio's own volatility", category="numerical",
       concept="port.portfolio_variance",
       feedback="With n equal to the number of assets, the formula is exact: it equals sqrt(w' Sigma w) for equal weights. "
       "If it does not, the averages are taken over the wrong entries.")
def exact(s):
    got = s.call("diversification_curve", COV, [45])
    w = np.full(45, 1 / 45)
    expect.close(float(got.iloc[0]), float(np.sqrt(w @ COV.to_numpy() @ w)), rel=1e-12, what="diversification_curve(cov, [45])")


@check("Effective holdings: weights, arrays or money", concept="port.effective_bets",
       feedback="Scale the input to sum to one, then take one over the sum of the squares. Twenty equal weights give 20; "
       "amounts in rand give the same answer as the weights they imply.")
def holdings(s):
    expect.close(s.call("effective_holdings", np.full(20, 0.05)), 20.0, kind="closed_form", what="effective_holdings(twenty equal weights)")
    values = HOLD["value_zar"]
    ref = 1 / float(((values / values.sum()) ** 2).sum())
    expect.close(s.call("effective_holdings", values), ref, kind="closed_form", what="effective_holdings(values_in_rand)")
    expect.close(s.call("effective_holdings", values / values.sum()), ref, kind="closed_form", what="effective_holdings(weights)")


@check("Uncorrelated assets: each is its own bet", category="edge", concept="port.effective_bets",
       feedback="With a diagonal covariance matrix the components are the assets themselves, so each asset's share of the "
       "variance is w_i^2 sigma_i^2 over the total.")
def diagonal(s):
    var = np.array([0.04, 0.09, 0.0225, 0.01])
    cov = labelled(np.diag(var), ["P", "Q", "R", "S"])
    w = pd.Series({"S": 0.4, "P": 0.3, "Q": 0.2, "R": 0.1})
    v = w.reindex(cov.index).to_numpy()
    shares = v**2 * var / np.sum(v**2 * var)
    expect.close(s.call("effective_bets", w, cov), 1 / float(np.sum(shares**2)), rel=1e-10, what="effective_bets(weights, diagonal_cov)")


@check("One common factor: about one bet", category="edge", concept="port.effective_bets",
       feedback="When every asset's variance is almost all one shared factor, almost all of the portfolio's variance "
       "lies on the first component, and the effective number of bets is close to one.")
def one_factor(s):
    beta = np.array([0.8, 1.0, 1.2, 0.9, 1.1])
    cov = labelled(np.outer(beta, beta) * 0.04 + np.diag(np.full(5, 1e-5)), list("VWXYZ"))
    got = s.call("effective_bets", pd.Series(0.2, index=list("VWXYZ")), cov)
    expect.true(1.0 <= got < 1.01, f"`effective_bets(equal weights, one-factor cov)` should be just above 1, but it gave {got!r}.")


@check("The Venter family", concept="la.explained_variance",
       feedback="Weight the holdings by their rand values, line the weights up with the covariance by ticker, and split "
       "the variance across the eigenvectors of the annualised covariance matrix.")
def venters(s):
    ref, _ = bets_by_svd(RET, HOLD["value_zar"])
    expect.close(s.call("effective_bets", HOLD["value_zar"], COV), ref, rel=1e-8, what="effective_bets(values, cov)")
    shuffled = HOLD["value_zar"].sample(frac=1.0, random_state=3)
    expect.close(s.call("effective_bets", shuffled, COV), ref, rel=1e-8, what="effective_bets(values_in_another_order, cov)")


@check("Inputs are left unchanged", category="quality", concept="port.diversification",
       feedback="Scale and align into new arrays; never divide the caller's weights in place.")
def no_mutation(s):
    s.expect_no_mutation("effective_holdings", HOLD["value_zar"].copy())
    s.expect_no_mutation("effective_bets", HOLD["value_zar"].copy(), COV.copy())
    s.expect_no_mutation("diversification_curve", COV.copy(), [1, 10])
