import numpy as np

from qcheck import check, expect


@check("Power iteration run for thirty steps")
def e1(s):
    expect.true(s.var("iterations") >= 30, "Set `iterations = 30` and run.")


@check("The top direction's share of the variance")
def e2(s):
    values = s.var("values")
    expect.true(abs(float(s.var("share")) - float(values[-1] / values.sum())) < 1e-12, "`share` should be `values[-1] / values.sum()`.")


@check("The eigen equation checked")
def e3(s):
    Sigma, values, vectors = s.var("Sigma"), s.var("values"), s.var("vectors")
    expected = float(np.abs(Sigma @ vectors[:, -1] - values[-1] * vectors[:, -1]).max())
    expect.true(abs(float(s.var("gap")) - expected) < 1e-15, "`gap` should be the largest entry of `|Sigma @ v - lambda * v|`.")


@check("The top direction as a portfolio")
def e4(s):
    weights = s.var("weights")
    vectors = s.var("vectors")
    top = vectors[:, -1]
    expect.true(
        isinstance(weights, np.ndarray) and np.allclose(weights, top / top.sum()),
        "`weights` should be `top / top.sum()` with `top = vectors[:, -1]`.",
    )
