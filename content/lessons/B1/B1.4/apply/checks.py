import csv

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, chart_title, expect, short

_CACHE = {}
FLAGSHIP = ["MWEI", "HAEF", "SGBE", "KGLD"]
WEIGHTS = [0.40, 0.15, 0.35, 0.10]


def navs():
    """Every fund's NAV by date, read with csv only."""
    if "navs" not in _CACHE:
        with open("fund_prices.csv", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        _CACHE["dates"] = sorted({row["date"] for row in rows})
        _CACHE["navs"] = {(row["date"], row["fund_id"]): float(row["nav"]) for row in rows}
    return _CACHE["dates"], _CACHE["navs"]


def reference_returns(funds):
    dates, nav = navs()
    P = np.array([[nav[(d, f)] for f in funds] for d in dates])
    return P[1:] / P[:-1] - 1


def returns_frame(funds):
    dates, nav = navs()
    return pd.DataFrame(reference_returns(funds), index=dates[1:], columns=funds)


def reference_volatility(w, X):
    """The sample volatility of the portfolio's own daily returns, annualised: no covariance matrix at all."""
    daily = (X * np.asarray(w)).sum(axis=1)
    mean = daily.mean()
    return float(np.sqrt(((daily - mean) ** 2).sum() / (len(daily) - 1) * 252))


def heatmap_cells(fig, n=len(FLAGSHIP)):
    """(axes, mappable) for the heatmap on a figure: an image (imshow, matshow) or a mesh (sns.heatmap,
    pcolormesh) with one cell per pair of funds. A colorbar's own mesh has a different size and is skipped."""
    for ax in fig.axes:
        for m in list(ax.images) + list(ax.collections):
            if hasattr(m, "get_clim") and m.get_array() is not None and np.size(m.get_array()) == n * n:
                return ax, m
    return None, None


def reference_naive(w, X):
    total = 0.0
    for j in range(X.shape[1]):
        column = X[:, j]
        total += w[j] * np.sqrt(((column - column.mean()) ** 2).sum() / (len(column) - 1) * 252)
    return float(total)


@check(
    "daily_returns: 782 days of simple returns, columns in the order asked for",
    concept="ds.pandas_pct_change",
    feedback="Pivot the NAVs to dates by funds, select the columns in the order of `funds`, take "
    "`pct_change(fill_method=None)` and drop the first row, which has no previous day.",
)
def returns_table(s):
    found = s.call("daily_returns", pd.read_csv("fund_prices.csv"), FLAGSHIP)
    expect.is_type(found, pd.DataFrame, what="daily_returns(fund_prices, funds)")
    expect.equal(list(found.columns), FLAGSHIP, what="list(daily_returns(fund_prices, funds).columns)")
    expected = reference_returns(FLAGSHIP)
    expect.true(found.shape == expected.shape, f"`daily_returns(fund_prices, funds)` has shape {found.shape}; it should be {expected.shape}.")
    for index in [(0, 0), (0, 2), (400, 1), (781, 3)]:
        expect.close(float(found.iloc[index]), float(expected[index]), kind="closed_form", what=f"daily_returns(...).iloc[{index[0]}, {index[1]}]")
    other = s.call("daily_returns", pd.read_csv("fund_prices.csv"), ["SGBE", "MWEI"])
    expect.equal(list(other.columns), ["SGBE", "MWEI"], what="list(daily_returns(fund_prices, ['SGBE', 'MWEI']).columns)")


@check(
    "portfolio_volatility: the flagship as a whole",
    concept="la.quadratic_forms",
    feedback="The portfolio's variance is w' Sigma w with the sample covariance matrix of the daily returns; "
    "annualise the volatility with sqrt(252). It equals the sample volatility (ddof=1) of the portfolio's own "
    "daily returns.",
)
def flagship(s):
    X = reference_returns(FLAGSHIP)
    found = s.call("portfolio_volatility", WEIGHTS, returns_frame(FLAGSHIP))
    expect.close(found, reference_volatility(WEIGHTS, X), kind="closed_form", what="portfolio_volatility(weights, returns)")


@check(
    "naive_volatility: the weighted sum of the funds' own volatilities",
    concept="la.covariance_matrix",
    feedback="Each fund's sample volatility (ddof=1), annualised, times its weight, added up. `np.std` divides by "
    "T unless told `ddof=1`; pandas' `.std()` already uses ddof=1. The diagonal of the covariance matrix holds "
    "the same variances.",
)
def naive(s):
    X = reference_returns(FLAGSHIP)
    found = s.call("naive_volatility", WEIGHTS, returns_frame(FLAGSHIP))
    expect.close(found, reference_naive(WEIGHTS, X), kind="closed_form", what="naive_volatility(weights, returns)")


@check(
    "Two funds, and the gap between the two measures",
    concept="la.correlation_matrix",
    feedback="For equity and bonds, whose correlation is negative, the portfolio's volatility is well below the "
    "weighted sum. Both functions must work for any number of columns, with weights in the order of the columns.",
)
def two_funds(s):
    pair = ["SGBE", "MWEI"]
    X = reference_returns(pair)
    frame = returns_frame(pair)
    w = [0.5, 0.5]
    expect.close(s.call("portfolio_volatility", w, frame), reference_volatility(w, X), kind="closed_form", what="portfolio_volatility([0.5, 0.5], SGBE and MWEI)")
    expect.close(s.call("naive_volatility", w, frame), reference_naive(w, X), kind="closed_form", what="naive_volatility([0.5, 0.5], SGBE and MWEI)")


@check(
    "A portfolio of one fund has nothing to diversify against",
    category="edge",
    concept="la.quadratic_forms",
    feedback="With all the weight on one fund, w' Sigma w is that fund's own variance, so the two measures must "
    "agree exactly: the fund's annualised volatility.",
)
def one_fund(s):
    X = reference_returns(FLAGSHIP)
    frame = returns_frame(FLAGSHIP)
    single = [0.0, 1.0, 0.0, 0.0]
    a = s.call("portfolio_volatility", single, frame)
    b = s.call("naive_volatility", single, frame)
    expect.close(a, reference_naive(single, X), kind="closed_form", what="portfolio_volatility([0, 1, 0, 0], returns)")
    expect.close(b, reference_naive(single, X), kind="closed_form", what="naive_volatility([0, 1, 0, 0], returns)")


@check(
    "Neither volatility function modifies the returns",
    category="quality",
    concept="fin.portfolio_weights",
    feedback="The committee pack reuses the same returns for every figure. Compute from them without writing "
    "into them, for example without adding a portfolio column to the DataFrame.",
)
def untouched(s):
    s.expect_no_mutation("portfolio_volatility", WEIGHTS, returns_frame(FLAGSHIP))
    s.expect_no_mutation("naive_volatility", WEIGHTS, returns_frame(FLAGSHIP))


@check(
    "correlation_heatmap: the correlation matrix on a scale fixed from -1 to 1",
    concept="ds.heatmaps",
    feedback="Pass `vmin=-1, vmax=1, center=0` to `sns.heatmap` (or `vmin=-1, vmax=1` to `imshow` with a "
    "diverging colour map), so that white means no correlation and the colours mean the same on every chart. "
    "Left to itself, the scale stretches from the smallest correlation present to the largest. Return the "
    "figure you drew on.",
)
def heatmap(s):
    import matplotlib.figure

    frame = returns_frame(FLAGSHIP)
    fig = s.call("correlation_heatmap", frame)
    expect.is_type(fig, matplotlib.figure.Figure, what="correlation_heatmap(returns)")
    ax, mesh = heatmap_cells(fig)
    expect.true(mesh is not None, "`correlation_heatmap(returns)` drew no 4 by 4 heatmap on the figure it returned.")
    low, high = mesh.get_clim()
    expect.true(abs(low + 1) < 1e-9 and abs(high - 1) < 1e-9,
                f"The colour scale runs from {low:.3f} to {high:.3f}; it should run from -1 to 1.")
    values = np.asarray(mesh.get_array(), dtype=float).reshape(4, 4)
    expected = np.corrcoef(reference_returns(FLAGSHIP), rowvar=False)
    expect.true(np.allclose(values, expected, atol=1e-9), "The heatmap's cells do not hold the correlation matrix of the returns.")


@check(
    "The heatmap is labelled for the committee",
    category="quality",
    concept="ds.heatmaps",
    feedback="The committee must be able to read which fund is which and what the chart shows: fund names on "
    "both axes, and a title.",
)
def labelled(s):
    import matplotlib.figure

    frame = returns_frame(FLAGSHIP)
    fig = s.call("correlation_heatmap", frame)
    expect.is_type(fig, matplotlib.figure.Figure, what="correlation_heatmap(returns)")
    ax, mesh = heatmap_cells(fig)
    expect.true(ax is not None, "`correlation_heatmap(returns)` drew no 4 by 4 heatmap to label.")
    xs = [t.get_text() for t in ax.get_xticklabels()]
    ys = [t.get_text() for t in ax.get_yticklabels()]
    expect.true(xs == FLAGSHIP and ys == FLAGSHIP, f"The axes are labelled {xs} and {ys}; both should read {FLAGSHIP}.")
    expect.true(bool(chart_title(ax).strip()) or bool(fig.texts), "The heatmap needs a title.")
