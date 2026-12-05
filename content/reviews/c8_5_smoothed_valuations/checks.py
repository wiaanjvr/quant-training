import numpy as np
import pandas as pd

from qcheck import check, expect, short

HALSEY = pd.read_csv("halsey_monthly.csv")["return"]


def reference(x, k):
    x = list(map(float, x))
    m = sum(x) / len(x)
    return sum((x[t] - m) * (x[t - k] - m) for t in range(k, len(x))) / sum((v - m) ** 2 for v in x)


def agree(s, x, max_lag, label):
    got = s.call("autocorrelations", x, max_lag)
    expect.true(isinstance(got, pd.Series), f"`autocorrelations({label})` should return a Series indexed by lag, but it returned {short(got)}.")
    expect.equal([int(k) for k in got.index], list(range(1, max_lag + 1)), what=f"list(autocorrelations({label}).index)")
    for k in range(1, max_lag + 1):
        expect.close(got.loc[k], reference(x, k), kind="numerical", what=f"autocorrelations({label})[{k}]")


@check("Halsey's autocorrelations, lags 1 to 6", concept="qr.autocorrelation",
       feedback="Centre all the returns on one mean; each lag's sum of products k months apart is divided by the total sum of squares.")
def halsey(s):
    agree(s, HALSEY, 6, "halsey_returns, 6")


@check("Any returns, any number of lags", category="edge", concept="qr.autocorrelation",
       feedback="Work for a plain list and for the number of lags you are given, indexing the result 1 to max_lag.")
def other(s):
    rng = np.random.default_rng(20261221)
    agree(s, [round(float(v), 5) for v in rng.normal(0.001, 0.02, 40)], 3, "a list of 40 returns, 3")


@check("The returns are not changed", category="quality", concept="qr.autocorrelation",
       feedback="Centre a copy: `np.array(returns, dtype=float)` makes one; subtracting the mean in place changes the caller's data.")
def unchanged(s):
    s.expect_no_mutation("autocorrelations", np.array(HALSEY.to_numpy()), 4)
    s.expect_no_mutation("autocorrelations", HALSEY.copy(), 4)
