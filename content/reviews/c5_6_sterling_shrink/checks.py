import numpy as np
import pandas as pd

from qcheck import check, expect, short

_sec = pd.read_csv("securities.csv")
GBP = sorted(_sec.loc[_sec["currency"] == "GBP", "ticker"])
_px = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
COV = _px[GBP].pct_change().iloc[-126:].cov() * 252


def reference(cov, lam):
    S = cov.to_numpy(float)
    n = len(S)
    sd = np.sqrt(np.diag(S))
    rho = [S[i, j] / (sd[i] * sd[j]) for i in range(n) for j in range(n) if i != j]
    target = np.diag(sd) @ (np.mean(rho) * np.ones((n, n)) + (1 - np.mean(rho)) * np.eye(n)) @ np.diag(sd)
    return (1 - lam) * S + lam * target


@check("The sterling matrix shrunk halfway", concept="opt.shrinkage_inputs",
       feedback="Keep every variance, replace every correlation by the mean of the off-diagonal correlations, and mix: "
       "(1 - lambda) cov + lambda F.")
def halfway(s):
    got = s.call("shrink_to_constant_correlation", COV, 0.5)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == GBP and list(got.columns) == GBP,
                f"`shrink_to_constant_correlation(cov, 0.5)` should return a DataFrame labelled like cov; it returned {short(got)}.")
    err = np.abs(got.to_numpy(float) - reference(COV, 0.5)).max()
    expect.true(err <= 1e-12, f"`shrink_to_constant_correlation(cov, 0.5)` differs from the formula by up to {err:.2e}.")


@check("Intensities 0 and 1", category="edge", concept="opt.shrinkage_inputs",
       feedback="At 0 the matrix comes back unchanged; at 1 it is the constant-correlation target itself.")
def limits(s):
    got = s.call("shrink_to_constant_correlation", COV, 0.0)
    expect.true(np.allclose(got.to_numpy(float), COV.to_numpy(), rtol=1e-12, atol=0), "Intensity 0 should return the matrix unchanged.")
    got = s.call("shrink_to_constant_correlation", COV, 1.0)
    expect.true(np.abs(got.to_numpy(float) - reference(COV, 1.0)).max() <= 1e-12, "Intensity 1 should return the target.")


@check("A matrix in another order", category="edge", concept="opt.shrinkage_inputs",
       feedback="Work with the labels the matrix comes with and return it in its own order.")
def other_order(s):
    cov = COV.iloc[::-1, ::-1]
    got = s.call("shrink_to_constant_correlation", cov, 0.3)
    expect.equal(list(got.index), list(cov.index), what="list(shrink_to_constant_correlation(cov_reversed, 0.3).index)")
    expect.true(np.abs(got.to_numpy(float) - reference(cov, 0.3)).max() <= 1e-12, "The values differ from the formula on the reordered matrix.")
