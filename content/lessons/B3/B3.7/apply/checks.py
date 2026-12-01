import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short


def returns():
    rows = {}
    for row in pd.read_csv("fund_prices.csv").itertuples():
        rows.setdefault(row.fund_id, []).append((row.date, row.nav))
    out = {}
    for fund, values in rows.items():
        values.sort()
        out[fund] = pd.Series([b / a - 1 for (_, a), (_, b) in zip(values, values[1:])], index=[d for d, _ in values[1:]])
    return pd.DataFrame(out)


R = returns()
P = 0.6 * R["MWEI"] + 0.4 * R["SGBE"]
Y = R["KGLD"]


def mixed_vol(p, y, w):
    """Measured directly: build the mix day by day and take its sample standard deviation."""
    m = (1 - w) * np.asarray(p) + w * np.asarray(y)
    return float(np.std(m, ddof=1) * math.sqrt(252))


def grid_best(p, y):
    """The minimising share by bisection on the derivative of the measured variance, not by the closed form."""
    def slope(w):
        return (mixed_vol(p, y, w + 1e-7) ** 2 - mixed_vol(p, y, w - 1e-7) ** 2)
    lo, hi = -1.0, 2.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if slope(mid) < 0 else (lo, mid)
    return (lo + hi) / 2


@check("The sample covariance uses ddof=1", concept="prob.covariance",
       feedback="Divide the sum of the products of deviations by n - 1, as `np.cov(x, y)[0, 1]` and pandas do by "
       "default. Mixing ddof=0 covariances with ddof=1 variances breaks every identity that follows.")
def covariance(s):
    expect.close(s.call("sample_covariance", P, Y), float(np.cov(P, Y)[0, 1]), kind="closed_form", what="sample_covariance(balanced, gold)")
    expect.close(s.call("sample_covariance", [0.01, 0.03, -0.02], [0.02, 0.0, -0.01]), 0.0005 / 3, kind="closed_form",
                 what="sample_covariance([0.01, 0.03, -0.02], [0.02, 0.0, -0.01])")


@check("The mix's volatility at 0, 10% and 30% gold", concept="prob.sum_variance",
       feedback="Var((1 - w)P + wY) = (1 - w)^2 Var P + w^2 Var Y + 2w(1 - w) Cov(P, Y), with every term from the same "
       "ddof. Annualise the square root with sqrt(252).")
def vols(s):
    got = s.call("mix_volatility", P, Y, [0.0, 0.1, 0.3])
    expect.seq_close(list(got), [mixed_vol(P, Y, w) for w in (0.0, 0.1, 0.3)], tol=1e-12, what="mix_volatility(balanced, gold, [0.0, 0.1, 0.3])")


@check("At w = 1 the mix is the candidate itself", category="edge", concept="prob.sum_variance",
       feedback="With all of the mix in y, the cross term and p's term vanish and the volatility is y's own. Shares "
       "outside 0 to 1 (borrowing, or selling short) follow the same formula.")
def ends(s):
    got = s.call("mix_volatility", P, Y, [1.0, -0.2, 1.5])
    expect.seq_close(list(got), [mixed_vol(P, Y, w) for w in (1.0, -0.2, 1.5)], tol=1e-12, what="mix_volatility(balanced, gold, [1.0, -0.2, 1.5])")


@check("The best share of gold is about 0.31", concept="prob.sum_variance",
       feedback="The variance of the mix is a parabola in w. Its minimum is where the derivative is zero: "
       "w* = (Var P - Cov(P, Y)) / (Var P + Var Y - 2 Cov(P, Y)).")
def best(s):
    expect.close(s.call("best_share", P, Y), grid_best(P, Y), tol=1e-7, what="best_share(balanced, gold)")


@check("Gold's mean on the portfolio's worst 5% of days", concept="prob.conditional_distributions",
       feedback="Condition on the portfolio, not on gold: find the days when the portfolio's return is at or below its "
       "5% quantile (`np.quantile`, default method), then average gold's return on exactly those days.")
def bad_days(s):
    cut = float(np.quantile(P, 0.05))
    want = float(np.mean([y for p, y in zip(P, Y) if p <= cut]))
    expect.close(s.call("bad_day_mean", Y, P, 0.05), want, kind="closed_form", what="bad_day_mean(gold, balanced, 0.05)")


@check("A bad day is at or below the quantile", category="edge", concept="prob.conditional_distributions",
       feedback="Include the day that sits exactly on the quantile. With five portfolio returns and q = 0.25, the "
       "quantile is the second-lowest return, and the mean covers two days, not one.")
def boundary(s):
    p = [-0.03, -0.01, 0.0, 0.02, 0.04]
    y = [0.01, 0.02, -0.01, 0.0, 0.03]
    expect.close(s.call("bad_day_mean", y, p, 0.25), 0.015, kind="closed_form", what="bad_day_mean(y, p, 0.25)")


@check("Hidden check", hidden=True, category="numerical", concept="prob.sum_variance",
       feedback="A hidden case mixes another pair of funds, including one that raises the portfolio's volatility. "
       "The formula must use the series it is given, and agree with measuring each mix directly.")
def other_pair(s):
    p2, y2 = 0.5 * R["MWEI"] + 0.5 * R["SGBE"], R["HAEF"]
    got = s.call("mix_volatility", p2, y2, [0.0, 0.2])
    expect.seq_close(list(got), [mixed_vol(p2, y2, w) for w in (0.0, 0.2)], tol=1e-12, what="another pair")
    expect.close(s.call("best_share", p2, y2), grid_best(p2, y2), tol=1e-7, what="another pair, best share")


@check("Hidden check", hidden=True, category="edge", concept="prob.covariance",
       feedback="A hidden case passes plain NumPy arrays and lists rather than Series. Convert the inputs, and do not "
       "rely on a pandas index.")
def arrays(s):
    p, y = P.to_numpy(), Y.to_numpy()
    expect.close(s.call("sample_covariance", list(p), list(y)), float(np.cov(p, y)[0, 1]), kind="closed_form", what="lists")
    expect.close(s.call("bad_day_mean", y, p, 0.10), float(y[p <= np.quantile(p, 0.10)].mean()), kind="closed_form", what="arrays")
