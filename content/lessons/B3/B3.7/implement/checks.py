import math

import numpy as np

from qcheck import check, expect, short

EQUITY = [-0.20, 0.06, 0.18]
GOLD = [-0.18, 0.02, 0.26]
JOINT = [[0.02, 0.05, 0.08], [0.10, 0.30, 0.10], [0.13, 0.17, 0.05]]


def ref(joint, xs, ys):
    """Moments by enumerating the pairs as a list of (x, y, p), as if sampling the joint table."""
    cells = [(x, y, joint[i][j]) for i, x in enumerate(xs) for j, y in enumerate(ys)]
    ex = sum(x * p for x, _, p in cells)
    ey = sum(y * p for _, y, p in cells)
    exx = sum(x * x * p for x, _, p in cells)
    eyy = sum(y * y * p for _, y, p in cells)
    exy = sum(x * y * p for x, y, p in cells)
    return {"ex": ex, "ey": ey, "vx": exx - ex * ex, "vy": eyy - ey * ey, "cov": exy - ex * ey, "cells": cells}


R = ref(JOINT, EQUITY, GOLD)


def direct_sd(joint, xs, ys, w):
    """LOTUS over the pairs: the mix's return in each cell, then its variance."""
    cells = ref(joint, xs, ys)["cells"]
    m = sum((w * x + (1 - w) * y) * p for x, y, p in cells)
    return math.sqrt(sum(((w * x + (1 - w) * y) - m) ** 2 * p for x, y, p in cells))


def arr(s, name, *args):
    got = s.call(name, *args)
    return got


@check("The margins are the row and column totals", concept="prob.joint",
       feedback="X's distribution on its own adds each row across the columns; Y's adds each column down the rows. "
       "Return the row totals first.")
def margins(s):
    got = s.call("marginals", JOINT)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`marginals(JOINT)` should be a tuple (p_x, p_y), but it is {short(got)}.")
    expect.seq_close(list(np.asarray(got[0], dtype=float)), [0.15, 0.50, 0.35], tol=1e-12, what="marginals(JOINT)[0]")
    expect.seq_close(list(np.asarray(got[1], dtype=float)), [0.25, 0.52, 0.23], tol=1e-12, what="marginals(JOINT)[1]")


@check("A table that is not a distribution is rejected", category="edge", concept="prob.joint",
       feedback="The cells of a joint distribution are probabilities: none is negative and together they add up to 1. "
       "Raise ValueError for anything else.")
def invalid(s):
    f = s.fn("marginals")
    expect.raises(ValueError, f, [[0.5, 0.2], [0.2, 0.2]], what="marginals([[0.5, 0.2], [0.2, 0.2]])")
    expect.raises(ValueError, f, [[0.6, -0.1], [0.3, 0.2]], what="marginals([[0.6, -0.1], [0.3, 0.2]])")


@check("Conditional distributions: a row rescaled to add up to 1", concept="prob.conditional_distributions",
       feedback="P(Y = y | X = x) = P(X = x, Y = y) / P(X = x): divide the row by its total, not by the column total "
       "or by 1.")
def conditional(s):
    for i in range(3):
        row = JOINT[i]
        got = list(np.asarray(s.call("conditional_y", JOINT, i), dtype=float))
        expect.seq_close(got, [c / sum(row) for c in row], tol=1e-12, what=f"conditional_y(JOINT, {i})")
    expect.raises(ValueError, s.fn("conditional_y"), [[0.0, 0.0], [0.4, 0.6]], 0, what="conditional_y([[0.0, 0.0], [0.4, 0.6]], 0)")


@check("Gold's conditional expectations, and the law of total expectation", concept="prob.conditional_distributions",
       feedback="E[Y | X = x] is the mean of Y under the conditional distribution for that row. Averaging the three, "
       "weighted by P(X = x), must give back E[Y].")
def cond_means(s):
    got = list(np.asarray(s.call("conditional_means", JOINT, GOLD), dtype=float))
    want = [sum(y * JOINT[i][j] for j, y in enumerate(GOLD)) / sum(JOINT[i]) for i in range(3)]
    expect.seq_close(got, want, tol=1e-12, what="conditional_means(JOINT, GOLD)")
    expect.close(sum(g * sum(JOINT[i]) for i, g in enumerate(got)), R["ey"], kind="closed_form",
                 what="sum of conditional_means(JOINT, GOLD) weighted by P(X = x)")


@check("Covariance and correlation of equities and gold", concept="prob.covariance",
       feedback="Cov(X, Y) is the sum over all nine cells of (x - mu_X)(y - mu_Y) times the cell's probability, with the "
       "means from the margins. The correlation divides it by both standard deviations.")
def cov_corr(s):
    expect.close(s.call("covariance", JOINT, EQUITY, GOLD), R["cov"], kind="closed_form", what="covariance(JOINT, EQUITY, GOLD)")
    expect.close(s.call("correlation", JOINT, EQUITY, GOLD), R["cov"] / math.sqrt(R["vx"] * R["vy"]), kind="closed_form",
                 what="correlation(JOINT, EQUITY, GOLD)")


@check("Independent tables, and dependence without correlation", category="edge", concept="prob.covariance",
       feedback="When every cell is the product of its margins the covariance is 0. It is also 0 for a table in which Y "
       "is determined by X but not along a straight line, such as Y = X squared: zero correlation is not independence.")
def zero(s):
    indep = (np.outer([0.15, 0.50, 0.35], [0.25, 0.52, 0.23])).tolist()
    expect.close(s.call("covariance", indep, EQUITY, GOLD), 0.0, tol=1e-15, what="covariance(product of the margins, EQUITY, GOLD)")
    square = [[0, 0, 1 / 3], [1 / 3, 0, 0], [0, 0, 1 / 3]]       # X in (-1, 0, 1), Y = X^2 in (0, 0.5, 1)
    expect.close(s.call("correlation", square, [-1.0, 0.0, 1.0], [0.0, 0.5, 1.0]), 0.0, tol=1e-12,
                 what="correlation(Y = X squared)")


@check("The 80/20 mix is calmer than either asset", concept="prob.sum_variance",
       feedback="Var(wX + (1 - w)Y) = w^2 Var X + (1 - w)^2 Var Y + 2w(1 - w) Cov(X, Y). The cross term is negative here, "
       "which is why the mix's standard deviation falls below both assets'.")
def mix(s):
    for w in (1.0, 0.0, 0.8):
        expect.close(s.call("mix_sd", JOINT, EQUITY, GOLD, w), direct_sd(JOINT, EQUITY, GOLD, w), kind="closed_form",
                     what=f"mix_sd(JOINT, EQUITY, GOLD, {w})")


@check("The variance formula agrees with the mix computed cell by cell", category="numerical", concept="prob.sum_variance",
       feedback="Computed directly, the mix returns w x + (1 - w) y in each cell with that cell's probability. Your "
       "formula must give the same standard deviation for any weight and any table.")
def formula(s):
    other = [[0.05, 0.10, 0.05], [0.05, 0.40, 0.05], [0.05, 0.10, 0.15]]
    for w in (0.3, 0.55, 1.2):
        expect.close(s.call("mix_sd", other, [-0.1, 0.03, 0.12], [-0.05, 0.0, 0.3], w), direct_sd(other, [-0.1, 0.03, 0.12], [-0.05, 0.0, 0.3], w),
                     kind="closed_form", what=f"mix_sd(another table, ..., {w})")
