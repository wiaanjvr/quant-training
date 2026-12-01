import csv

import numpy as np
import pandas as pd

from qcheck import CheckFailed, chart_title, check, expect, short

_CACHE = {}


def data():
    """The sleeve's returns (782, 40), its tickers, and the index's daily returns, read with csv only."""
    if "X" not in _CACHE:
        with open("equity_sleeve.csv", encoding="utf-8", newline="") as handle:
            tickers = [row["ticker"] for row in csv.DictReader(handle)]
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            close = {(row["date"], row["ticker"]): float(row["close"]) for row in csv.DictReader(handle) if row["ticker"] in tickers}
        dates = sorted({d for d, _ in close})
        P = np.array([[close[(d, t)] for t in tickers] for d in dates])
        with open("index.csv", encoding="utf-8", newline="") as handle:
            level = {row["date"]: float(row["level"]) for row in csv.DictReader(handle)}
        L = np.array([level[d] for d in dates])
        _CACHE.update(X=P[1:] / P[:-1] - 1, tickers=tickers, index=L[1:] / L[:-1] - 1)
    return _CACHE["X"].copy(), list(_CACHE["tickers"]), _CACHE["index"].copy()


def reference(X):
    """Eigen-decomposition of the sample covariance matrix, largest first, signed by the convention."""
    values, V = np.linalg.eigh(np.cov(X, rowvar=False))
    values, V = values[::-1], V[:, ::-1]
    V = V * np.sign(V.sum(axis=0))
    return values, V, (X - X.mean(axis=0)) @ V


def table_of(s, X):
    table = s.call("explained_table", X)
    if not isinstance(table, pd.DataFrame):
        raise CheckFailed(f"`explained_table(X)` should give a DataFrame, but gave {short(table)}.")
    return table


@check(
    "explained_table: variances, shares and cumulative shares, PC1 first",
    concept="la.explained_variance",
    feedback="One row per component, labelled PC1, PC2 and so on, with the daily variance (ddof=1), its share of "
    "the total, and the running total of the shares, which ends at one.",
)
def table(s):
    X, tickers, index = data()
    found = table_of(s, X)
    expect.equal(list(found.columns), ["variance", "ratio", "cumulative"], what="explained_table(X).columns")
    expect.equal(list(found.index[:3]) + [found.index[-1]], ["PC1", "PC2", "PC3", "PC40"], what="explained_table(X).index")
    values, _, _ = reference(X)
    expect.true(np.allclose(found["variance"].to_numpy(dtype=float), values, rtol=1e-8, atol=1e-16), "The `variance` column differs from the covariance matrix's eigenvalues.")
    expect.true(np.allclose(found["ratio"].to_numpy(dtype=float), values / values.sum(), rtol=1e-8), "The `ratio` column should be each variance over their total.")
    expect.close(float(found["cumulative"].iloc[17]), float(np.cumsum(values / values.sum())[17]), rel=1e-8, what="explained_table(X)['cumulative'] at PC18")
    expect.close(float(found["cumulative"].iloc[-1]), 1.0, tol=1e-12, what="the last cumulative share")


@check(
    "scree_chart: bars, a cumulative line, labels, and an axis from zero",
    concept="ds.matplotlib_basics",
    feedback="Draw the first k shares with `ax.bar` and the cumulative shares with `ax.plot` on the same axes, give "
    "the chart a title and both axis labels, and start the vertical axis at zero so that no bar looks bigger than "
    "it is. Return the figure.",
)
def chart(s):
    import matplotlib.figure

    X, tickers, index = data()
    values, _, _ = reference(X)
    ratio = values / values.sum()
    frame = pd.DataFrame({"variance": values, "ratio": ratio, "cumulative": np.cumsum(ratio)}, index=[f"PC{i}" for i in range(1, 41)])
    for k in (10, 15):
        fig = s.call("scree_chart", frame, k=k)
        expect.true(isinstance(fig, matplotlib.figure.Figure), f"`scree_chart(table, k={k})` should return a matplotlib Figure, not {type(fig).__name__}.")
        ax = fig.axes[0]
        heights = sorted((p.get_height() for p in ax.patches), reverse=True)
        expect.equal(len(heights), k, what=f"the number of bars in scree_chart(table, k={k})")
        expect.true(np.allclose(heights, ratio[:k], rtol=1e-9), "The bars should be the first k shares of variance.")
        lines = [line for line in ax.lines if len(line.get_ydata()) == k]
        expect.true(any(np.allclose(np.asarray(line.get_ydata(), dtype=float), np.cumsum(ratio)[:k], rtol=1e-9) for line in lines),
                    "The chart should also show the cumulative share as a line on the same axes.")
        expect.true(bool(chart_title(ax)) and bool(ax.get_xlabel()) and bool(ax.get_ylabel()), "Give the chart a title and label both axes.")
        expect.true(abs(ax.get_ylim()[0]) < 1e-12, f"The vertical axis starts at {ax.get_ylim()[0]:.3g}; start it at zero.")


@check(
    "market_check: the first component against the index",
    concept="la.pca_interpretation",
    feedback="The first component's daily scores are the centred returns times its loadings. Correlate them with the "
    "index's daily returns on the same days, and count the share of loadings above zero: about 0.90 and 1.0.",
)
def market(s):
    X, tickers, index = data()
    result = s.call("market_check", X, index)
    if not (isinstance(result, tuple) and len(result) == 2):
        raise CheckFailed(f"`market_check(X, index_returns)` should return a pair, but gave {short(result)}.")
    _, _, scores = reference(X)
    expect.close(float(result[0]), float(np.corrcoef(scores[:, 0], index)[0, 1]), rel=1e-8, what="the correlation from market_check")
    expect.close(float(result[1]), 1.0, tol=1e-12, what="the share of positive loadings from market_check")


@check(
    "leading_names: who drives the second, third and fifth components",
    concept="la.pca_interpretation",
    feedback="Take the component's column of signed loadings (1 means the first component), order the names by the "
    "absolute size of their loading, largest first, and return the first m as (ticker, loading) pairs with the "
    "signs kept.",
)
def leaders(s):
    X, tickers, index = data()
    _, V, _ = reference(X)
    for component in (2, 3, 5):
        found = s.call("leading_names", X, tickers, component, m=4)
        expected_order = np.argsort(-np.abs(V[:, component - 1]))[:4]
        expected = [(tickers[i], float(V[i, component - 1])) for i in expected_order]
        if not (isinstance(found, list) and len(found) == 4):
            raise CheckFailed(f"`leading_names(X, tickers, {component}, m=4)` should be a list of four pairs, not {short(found)}.")
        expect.equal([str(t) for t, _ in found], [t for t, _ in expected], what=f"the names leading component {component}")
        for (t, v), (_, w) in zip(found, expected):
            expect.close(float(v), w, rel=1e-6, what=f"{t}'s loading on component {component}")


@check(
    "leading_names on the first component, with the default m",
    category="edge",
    concept="la.pca",
    feedback="`component` counts from one, so the first component is column 0. With m left at its default, five "
    "names come back, every loading positive.",
)
def first(s):
    X, tickers, index = data()
    found = s.call("leading_names", X, tickers, 1)
    expect.true(isinstance(found, list) and len(found) == 5, f"`leading_names(X, tickers, 1)` should give five pairs, not {short(found)}.")
    expect.true(all(float(v) > 0 for _, v in found), "Every loading on the first component is positive under the sign convention.")


@check(
    "X is not modified",
    category="quality",
    concept="la.pca",
    feedback="Centre into a new array, `X - X.mean(axis=0)`, rather than subtracting in place.",
)
def untouched(s):
    X, tickers, index = data()
    s.expect_no_mutation("explained_table", X)
    s.expect_no_mutation("market_check", X, index)


@check(
    "leading_names honours m, and leaves X alone",
    category="edge",
    concept="la.pca_interpretation",
    feedback="Return exactly m pairs, the m largest loadings in absolute value, whatever m is; and compute from a "
    "centred copy rather than changing the returns you were given.",
)
def honours_m(s):
    X, tickers, index = data()
    _, V, _ = reference(X)
    for m in (2, 8):
        found = s.call("leading_names", X, tickers, 3, m=m)
        expected = [tickers[i] for i in np.argsort(-np.abs(V[:, 2]))[:m]]
        expect.equal([str(t) for t, _ in found] if isinstance(found, list) else found, expected, what=f"leading_names(X, tickers, 3, m={m})")
    s.expect_no_mutation("leading_names", X, tickers, 2)
