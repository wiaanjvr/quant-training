import math

import numpy as np

from qcheck import check, expect

Z = [0.25, -0.12, 0.18, 0.31, -0.20, 0.09]


def growth(r):
    return math.exp(sum(math.log1p(x) for x in r) / len(r)) - 1


@check("average_return and compound_growth for the Zielinskis", concept="calc.jensen",
       feedback="The average is the plain mean of the six returns. The compound growth is the product of the growth factors "
       "1 + r, to the power 1/6, less one: the rate that turns the start into the end.")
def two_numbers(s):
    expect.close(s.call("average_return", np.array(Z)), sum(Z) / 6, kind="closed_form", what="average_return(ZIELINSKI)")
    expect.close(s.call("compound_growth", np.array(Z)), growth(Z), kind="closed_form", what="compound_growth(ZIELINSKI)")


@check("drag and its estimate", concept="calc.jensen",
       feedback="The drag is the average less the compound growth. Its estimate is half the variance with ddof=0 "
       "(NumPy's default): about 1.75 points against an actual 1.71 for the Zielinskis.")
def drag(s):
    expect.close(s.call("drag", np.array(Z)), sum(Z) / 6 - growth(Z), kind="closed_form", what="drag(ZIELINSKI)")
    mean = sum(Z) / 6
    expect.close(s.call("drag_estimate", np.array(Z)), sum((x - mean) ** 2 for x in Z) / 6 / 2, kind="closed_form", what="drag_estimate(ZIELINSKI)")


@check("No volatility, no drag; more volatility, more drag", category="edge", concept="calc.jensen",
       feedback="Constant returns compound at exactly their average, so the drag is zero. Spreading the same average more "
       "widely raises the drag: Jensen's gap grows with the variance.")
def edge(s):
    expect.close(s.call("drag", np.full(5, 0.06)), 0.0, tol=1e-12, what="drag([0.06] * 5)")
    calm, wild = np.array([0.10, 0.00, 0.10, 0.00]), np.array([0.40, -0.30, 0.40, -0.30])
    expect.true(s.call("drag", wild) > s.call("drag", calm) > 0, "A wider spread of returns with the same average should have a larger drag.")
