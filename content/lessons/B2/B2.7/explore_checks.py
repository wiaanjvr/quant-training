import numpy as np

from qcheck import check, expect


@check("Past the edge of stability")
def e1(s):
    expect.true(s.var("surface") == "elongated" and float(s.var("lr")) > 0.1 and float(s.var("momentum")) == 0.0,
                "Run the elongated bowl with `lr = 0.105` and no momentum.")


@check("Momentum at a small learning rate")
def e2(s):
    expect.true(s.var("surface") == "elongated" and float(s.var("lr")) <= 0.01 and abs(float(s.var("momentum")) - 0.9) < 1e-12,
                "Run the elongated bowl with `lr = 0.005` and `momentum = 0.9`.")


@check("Raw years")
def e3(s):
    raw = s.var("raw")
    expect.true(raw[2] == "diverged", "`raw` should be `fit_line(years, log_revenue, 0.01, 500)`.")


@check("Centred years")
def e4(s):
    centred = s.var("centred")
    years, y = s.var("years"), s.var("log_revenue")
    slope = ((years - years.mean()) * (y - y.mean())).sum() / ((years - years.mean()) ** 2).sum()
    expect.true(centred[2] == "converged" and abs(float(centred[0][1]) - slope) < 1e-8,
                "`centred` should be `fit_line(years - years.mean(), log_revenue, 0.25, 500)`.")
