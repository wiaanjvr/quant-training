import numpy as np
import pandas as pd

from qcheck import check, expect, short

NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
CURVES = pd.read_csv("yield_curves.csv", parse_dates=["date"])
FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]
MODELS = {
    "cautious": {"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10},
    "income": {"MWEI": 0.40, "SGBE": 0.55, "KGLD": 0.05},
    "balanced": {"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10},
    "growth": {"MWEI": 0.85, "SGBE": 0.10, "KGLD": 0.05},
    "flagship": {"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10},
}


def reference_inputs(funds):
    x = NAV[funds].to_numpy()
    r = x[1:] / x[:-1] - 1
    dates = NAV.index[1:]
    usd = CURVES[(CURVES["currency"] == "USD") & (CURVES["tenor"] == "3M")]
    y = dict(zip(usd["date"], usd["yield"]))
    centred = r - r.mean(axis=0)
    return (pd.Series(r.mean(axis=0) * 252, index=funds),
            pd.DataFrame(centred.T @ centred / (len(r) - 1) * 252, index=funds, columns=funds),
            float(np.mean([y[d] for d in dates])))


MU, COV, RF = reference_inputs(FUNDS)
_S = COV.to_numpy()
_a, _b = np.linalg.solve(_S, np.ones(4)), np.linalg.solve(_S, MU.to_numpy())
A, B, C = _a.sum(), _b.sum(), MU.to_numpy() @ _b
D = A * C - B * B
SLOPE = float(np.sqrt((MU - RF).to_numpy() @ np.linalg.solve(_S, (MU - RF).to_numpy())))


def frontier_by_kkt(m):
    """Independent: solve the bordered optimality system for the frontier portfolio with return m."""
    K = np.block([[2 * _S, np.vstack([np.ones(4), MU.to_numpy()]).T], [np.vstack([np.ones(4), MU.to_numpy()]), np.zeros((2, 2))]])
    w = np.linalg.solve(K, np.r_[np.zeros(4), 1.0, m])[:4]
    return float(np.sqrt(w @ _S @ w))


def inputs(s, funds):
    got = s.call("optimiser_inputs", NAV, CURVES, funds)
    expect.true(isinstance(got, tuple) and len(got) == 3,
                f"`optimiser_inputs(nav, curves, {funds})` should return a tuple (mu, cov, rf), but it returned {short(got)}.")
    return got


def figure(s):
    import matplotlib.pyplot as plt
    fig = s.var("fig") if s.has("fig") else plt.gcf()
    expect.true(hasattr(fig, "axes") and fig.axes, "There is no matplotlib figure `fig` with axes. The brief asks for one.")
    points_lines, points_scatter = [], []
    for ax in fig.axes:
        for line in ax.lines:
            if hasattr(line, "get_xy1") and hasattr(line, "get_slope"):
                # ax.axline: an infinite line through xy1 and xy2 (or with a slope); read it at x = 0 and x = 1
                (x1, y1), xy2, slope = line.get_xy1(), line.get_xy2(), line.get_slope()
                if slope is None:
                    (x2, y2) = xy2
                    slope = (y2 - y1) / (x2 - x1) if x2 != x1 else np.nan
                y0 = y1 - slope * x1
                points_lines.append(np.array([[0.0, y0], [1.0, y0 + slope]], dtype=float))
                continue
            points_lines.append(np.column_stack([np.asarray(line.get_xdata(), float), np.asarray(line.get_ydata(), float)]))
        for coll in ax.collections:
            off = np.asarray(coll.get_offsets(), float)
            if off.size:
                points_scatter.append(off)
    return points_lines, points_scatter


@check("The optimiser's inputs", concept="port.mean_variance",
       feedback="mu is the mean daily return times 252, cov the sample covariance (ddof=1) times 252, both from the NAVs' "
       "daily returns; rf is the mean USD 3M yield on the dates of those returns.")
def optimiser(s):
    mu, cov, rf = inputs(s, FUNDS)
    expect.seq_close(pd.Series(mu).reindex(FUNDS).to_numpy(dtype=float), list(MU), tol=1e-12, what="optimiser_inputs(...)[0]")
    expect.seq_close(pd.DataFrame(cov).loc[FUNDS, FUNDS].to_numpy(dtype=float).ravel(), list(_S.ravel()), tol=1e-12,
                     what="optimiser_inputs(...)[1]")
    expect.close(rf, RF, tol=1e-12, what="optimiser_inputs(...)[2]")


@check("Any list of funds", category="edge", concept="port.mean_variance",
       feedback="Nothing in the inputs is specific to four funds: select the listed columns and compute the same three things.")
def other_funds(s):
    funds = ["SGBE", "CPIT", "MWEF"]
    mu, cov, rf = inputs(s, funds)
    ref_mu, ref_cov, ref_rf = reference_inputs(funds)
    expect.seq_close(pd.Series(mu).reindex(funds).to_numpy(dtype=float), list(ref_mu), tol=1e-12, what=f"optimiser_inputs(nav, curves, {funds})[0]")
    expect.close(rf, ref_rf, tol=1e-12, what=f"optimiser_inputs(nav, curves, {funds})[2]")


@check("The five models against the frontier", concept="port.efficient_frontier",
       feedback="For each model: expected return w'mu, volatility sqrt(w' Sigma w), the frontier's volatility at that "
       "expected return, sqrt((A m^2 - 2 B m + C) / D), and Sharpe (m - rf) / volatility. Funds a model does not hold "
       "have weight zero.")
def models(s):
    got = s.call("model_positions", MODELS, MU, COV, RF)
    cols = ["expected_return", "volatility", "frontier_volatility", "sharpe"]
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == list(MODELS) and set(cols) <= set(got.columns),
                f"`model_positions(models, mu, cov, rf)` should be a DataFrame indexed {list(MODELS)} with columns {cols}; "
                f"it returned {short(got)}.")
    for name, weights in MODELS.items():
        w = pd.Series(weights).reindex(FUNDS).fillna(0.0).to_numpy()
        m, vol = float(w @ MU.to_numpy()), float(np.sqrt(w @ _S @ w))
        for col, value in (("expected_return", m), ("volatility", vol), ("frontier_volatility", frontier_by_kkt(m)),
                           ("sharpe", (m - RF) / vol)):
            expect.close(float(got.loc[name, col]), value, rel=1e-9, what=f"model_positions(...).loc['{name}', '{col}']")


@check("No model beats the frontier", category="numerical", concept="port.efficient_frontier",
       feedback="The frontier is the least volatility possible for each expected return, so every model's frontier "
       "volatility must be at or below its own.")
def below(s):
    got = s.call("model_positions", MODELS, MU, COV, RF)
    expect.true(bool((got["frontier_volatility"] <= got["volatility"] + 1e-12).all()),
                "Some model has a frontier volatility above its own volatility, which is impossible.")


@check("The chart shows the frontier", concept="ds.matplotlib_basics",
       feedback="Plot the frontier as a line of at least 20 points: for a range of expected returns m, the volatility "
       "sqrt((A m^2 - 2 B m + C) / D) on the horizontal axis and m on the vertical.")
def chart_frontier(s):
    lines, _ = figure(s)
    def on_frontier(xy):
        xy = xy[np.isfinite(xy).all(axis=1)]
        if len(xy) < 20:
            return False
        model = np.sqrt((A * xy[:, 1] ** 2 - 2 * B * xy[:, 1] + C) / D)
        return bool(np.allclose(xy[:, 0], model, rtol=1e-4, atol=1e-6))
    expect.true(any(on_frontier(xy) for xy in lines),
                "No line in the figure follows the frontier (volatility horizontal, expected return vertical, 20 points or more).")


@check("The chart shows the capital market line and the models", concept="port.capital_market_line",
       feedback="The capital market line starts at (0, rf) and rises with slope equal to the tangency portfolio's Sharpe "
       "ratio. Each model is a point at (its volatility, its expected return).")
def chart_cml(s):
    lines, scatters = figure(s)
    def is_cml(xy):
        xy = xy[np.isfinite(xy).all(axis=1)]
        return len(xy) >= 2 and np.allclose(xy[:, 1], RF + SLOPE * xy[:, 0], rtol=1e-4, atol=1e-6) and np.min(xy[:, 0]) <= 1e-9
    expect.true(any(is_cml(xy) for xy in lines), "No line in the figure starts at (0, rf) with the tangency portfolio's slope.")
    points = np.vstack(lines + scatters) if (lines or scatters) else np.zeros((0, 2))
    for name, weights in MODELS.items():
        w = pd.Series(weights).reindex(FUNDS).fillna(0.0).to_numpy()
        target = np.array([np.sqrt(w @ _S @ w), w @ MU.to_numpy()])
        expect.true(bool(np.any(np.all(np.abs(points - target) < 1e-6, axis=1))),
                    f"The {name} model is not plotted at (its volatility, its expected return).")


@check("Nothing passed in is changed", category="quality", concept="port.mean_variance",
       feedback="Select and compute into new objects; never add columns to the NAV or yield tables.")
def no_mutation(s):
    s.expect_no_mutation("optimiser_inputs", NAV.copy(), CURVES.copy(), FUNDS)
    s.expect_no_mutation("model_positions", {k: dict(v) for k, v in MODELS.items()}, MU.copy(), COV.copy(), RF)
