import numpy as np

from qcheck import check, expect, short


def reference(weights, vols, corr, premium):
    """Independent: the CAPM form, premium x beta of each asset against the benchmark."""
    w = np.array(weights, float)
    S = np.array(corr, float) * np.outer(vols, vols)
    beta = S @ w / (w @ S @ w)
    return premium / (w @ S @ w), list(premium * beta)


def result(s, *args):
    got = s.call("benchmark_implied", *args)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`benchmark_implied{args}` should return (delta, implied); it returned {short(got)}.")
    return got


@check("The pension trust's benchmark", concept="opt.implied_returns",
       feedback="delta = premium / (w' Sigma w) and implied = delta Sigma w, with Sigma built from the volatilities and correlations.")
def trust(s):
    args = ([0.7, 0.3], [0.16, 0.06], [[1.0, 0.1], [0.1, 1.0]], 0.04)
    got, ref = result(s, *args), reference(*args)
    expect.close(got[0], ref[0], kind="numerical", what="benchmark_implied(...)[0]")
    expect.seq_close(list(got[1]), ref[1], tol=1e-12, what="benchmark_implied(...)[1]")


@check("Three assets, and the premium adds back up", concept="opt.implied_returns",
       feedback="Weighted by the benchmark, the implied excess returns must add up to the premium: w' (delta Sigma w) = "
       "delta w' Sigma w = premium.")
def three(s):
    args = ([0.5, 0.3, 0.2], [0.18, 0.05, 0.14], [[1, 0.2, -0.1], [0.2, 1, 0.0], [-0.1, 0.0, 1]], 0.035)
    got, ref = result(s, *args), reference(*args)
    expect.seq_close(list(got[1]), ref[1], tol=1e-12, what="benchmark_implied(three assets)[1]")
    expect.close(float(np.dot(args[0], got[1])), 0.035, tol=1e-12, what="weights . implied")


@check("A hedging asset is implied to earn less than cash", category="edge", concept="opt.implied_returns",
       feedback="An asset that moves against the benchmark lowers its risk, so the benchmark holds it even at a negative "
       "implied excess return. Do not floor the result at zero.")
def hedge(s):
    args = ([0.8, 0.2], [0.18, 0.08], [[1.0, -0.6], [-0.6, 1.0]], 0.05)
    got, ref = result(s, *args), reference(*args)
    expect.seq_close(list(got[1]), ref[1], tol=1e-12, what="benchmark_implied(a hedge)[1]")
