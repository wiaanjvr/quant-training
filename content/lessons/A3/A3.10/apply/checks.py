import csv

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from qcheck import CheckFailed, check, expect, short

_CACHE = {}


def reference():
    """Independent reference: daily returns per ticker from the raw file, averaged by sector by hand."""
    if "returns" in _CACHE:
        return _CACHE["returns"]
    with open("securities.csv", encoding="utf-8", newline="") as handle:
        sector_of = {r["ticker"]: r["sector"] for r in csv.DictReader(handle)}
    closes = {}
    with open("prices.csv", encoding="utf-8", newline="") as handle:
        for r in csv.DictReader(handle):
            closes.setdefault(r["ticker"], {})[r["date"]] = float(r["close"])
    dates = sorted(next(iter(closes.values())))
    sectors = sorted(set(sector_of.values()))
    table = {}
    for sector in sectors:
        members = [t for t, s in sector_of.items() if s == sector]
        table[sector] = [
            sum(closes[t][today] / closes[t][yesterday] - 1 for t in members) / len(members)
            for yesterday, today in zip(dates, dates[1:])
        ]
    _CACHE["returns"] = pd.DataFrame(table, index=pd.to_datetime(dates[1:]))
    return _CACHE["returns"]


def inputs():
    return pd.read_csv("prices.csv", parse_dates=["date"]), pd.read_csv("securities.csv")


def player_returns(s):
    result = s.call("sector_returns", *inputs())
    expect.true(isinstance(result, pd.DataFrame), f"`sector_returns(prices, securities)` should return a DataFrame, but it returned {short(result)}.")
    return result


def heatmap(s, returns):
    fig = s.call("correlation_heatmap", returns)
    if not isinstance(fig, Figure):
        raise CheckFailed(f"`correlation_heatmap(returns)` should return the Figure, but it returned {short(fig)}.")
    for ax in fig.axes:
        grids = [c for c in ax.collections if hasattr(c, "norm") and c.get_array() is not None] + list(ax.images)
        if grids:
            fig.canvas.draw()
            return fig, ax, grids[0]
    plt.close(fig)
    raise CheckFailed("The figure has no heatmap. Draw one with `sns.heatmap(returns.corr(), ..., ax=ax)`.")


def luminance(colour):
    r, g, b = colour[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


@check(
    "sector_returns: one row per day after the first, one column per sector in alphabetical order",
    concept="ds.pandas_reshape",
    feedback="Pivot the long price table into one column per ticker with dates as the index, take daily "
    "returns, and drop the first day, which has no previous close. Then average the tickers of each sector.",
)
def shape(s):
    result = player_returns(s)
    ref = reference()
    expect.equal(list(result.columns), list(ref.columns), what="list(sector_returns(prices, securities).columns)")
    expect.equal(len(result), len(ref), what="len(sector_returns(prices, securities))")
    first = str(pd.Timestamp(result.index[0]).date())
    expect.equal(first, "2023-11-02", what="the first date in sector_returns(prices, securities)")


@check(
    "sector_returns: each sector's return is the plain average of its companies' daily returns",
    category="numerical",
    concept="ds.pandas_reshape",
    feedback="A sector's return on a day is the mean of its six companies' returns that day, each a decimal in its "
    "own listing currency. Average the returns, not the prices.",
)
def values(s):
    result = player_returns(s)
    ref = reference()
    for position in (0, 100, 500, len(ref) - 1):
        for sector in ref.columns:
            expect.true(sector in result.columns, f"The result has no column for {sector}.")
            expect.close(
                float(result[sector].iloc[position]), float(ref[sector].iloc[position]), tol=1e-12,
                what=f'sector_returns(prices, securities)["{sector}"].iloc[{position}]',
            )


@check(
    "sector_returns averages returns, not prices, and does not depend on the order of the rows",
    category="edge",
    concept="ds.pandas_reshape",
    feedback="A share at 1,000 and a share at 10 count equally in an equal-weighted sector, so average their "
    "returns; averaging their prices lets the expensive share decide. And compute each ticker's return from its "
    "own previous close: on a long table that is not sorted by ticker and date, a plain `pct_change()` mixes "
    "companies together. Pivoting first avoids both problems.",
)
def synthetic(s):
    prices = pd.DataFrame(
        {
            "date": pd.to_datetime(["2030-01-03", "2030-01-01", "2030-01-02", "2030-01-02", "2030-01-01", "2030-01-03",
                                    "2030-01-02", "2030-01-03", "2030-01-01"]),
            "ticker": ["A", "C", "B", "A", "A", "C", "C", "B", "B"],
            "close": [9.9, 50.0, 990.0, 11.0, 10.0, 51.0, 51.0, 1029.6, 1000.0],
            "volume": [100] * 9,
        }
    )
    securities = pd.DataFrame(
        {"ticker": ["A", "B", "C"], "name": ["Alpha", "Beta", "Gamma"], "sector": ["Energy", "Energy", "Utilities"],
         "currency": ["USD", "GBP", "ZAR"], "listed": ["2001-01-01"] * 3, "beta": [1.0, 1.0, 0.5]}
    )
    result = s.call("sector_returns", prices, securities)
    expect.true(isinstance(result, pd.DataFrame), f"`sector_returns(...)` should return a DataFrame, but it returned {short(result)}.")
    expect.equal(list(result.columns), ["Energy", "Utilities"], what="list(sector_returns(...).columns)")
    expect.seq_close(list(result["Energy"]), [0.045, -0.03], tol=1e-12, what='sector_returns(...)["Energy"]')
    expect.seq_close(list(result["Utilities"]), [0.02, 0.0], tol=1e-12, what='sector_returns(...)["Utilities"]')


@check(
    "sector_returns leaves the price and securities tables unchanged",
    category="edge",
    concept="ds.pandas_reshape",
    feedback="Build new tables with `pivot`, `set_index` and `groupby`; do not sort, re-index or add columns to the "
    "tables you were given.",
)
def no_mutation(s):
    s.expect_no_mutation("sector_returns", *inputs())


@check(
    "correlation_heatmap draws the correlation matrix of the returns, with the sectors on both axes",
    concept="ds.heatmaps",
    feedback="Pass `returns.corr()` to `sns.heatmap`: each cell is the correlation between the sector on its row and "
    "the sector on its column, and the DataFrame's labels become the tick labels.",
)
def matrix(s):
    returns = reference()
    fig, ax, grid = heatmap(s, returns)
    try:
        corr = returns.corr()
        rows = [t.get_text() for t in sorted(ax.get_yticklabels(), key=lambda t: t.get_position()[1]) if t.get_text()]
        cols = [t.get_text() for t in sorted(ax.get_xticklabels(), key=lambda t: t.get_position()[0]) if t.get_text()]
        expect.equal(sorted(rows), sorted(corr.index), what="the sector names along the y-axis")
        expect.equal(sorted(cols), sorted(corr.columns), what="the sector names along the x-axis")
        drawn = np.asarray(grid.get_array(), dtype=float).reshape(len(rows), len(cols))
        if grid in ax.images:
            want = corr.loc[rows, cols].to_numpy()
            want = want if np.allclose(drawn, want, atol=1e-9) else corr.loc[rows[::-1], cols].to_numpy()
        else:
            want = corr.loc[rows, cols].to_numpy()
        expect.true(np.allclose(drawn, want, atol=1e-9), "The heatmap's cells do not hold the correlation matrix of the returns.")
    finally:
        plt.close(fig)


@check(
    "The colour scale is fixed from -1 to +1, centred on zero",
    concept="ds.chart_design",
    feedback="Correlations live between -1 and +1. Left to itself, seaborn stretches its colours between the smallest "
    "and largest values present, so here 0.36 would take the colour of the far end of the scale. Pass `vmin=-1, "
    "vmax=1, center=0`.",
)
def fixed_scale(s):
    fig, ax, grid = heatmap(s, reference())
    try:
        low, high = grid.norm.vmin, grid.norm.vmax
        expect.true(
            low is not None and high is not None and abs(low + 1) < 1e-9 and abs(high - 1) < 1e-9,
            f"The colour scale runs from {low:.2f} to {high:.2f}; it should run from -1 to +1.",
        )
    finally:
        plt.close(fig)


@check(
    "The palette diverges from a neutral middle",
    concept="ds.heatmaps",
    feedback="A diverging palette such as `\"vlag\"`, `\"RdBu_r\"` or `\"coolwarm\"` has a neutral colour at zero and "
    "a different hue for each sign. A sequential palette (`\"viridis\"`, seaborn's default) darkens steadily from "
    "one end to the other, so it cannot show where zero is.",
)
def diverging(s):
    fig, ax, grid = heatmap(s, reference())
    try:
        ends = (luminance(grid.cmap(0.0)), luminance(grid.cmap(1.0)))
        middle = luminance(grid.cmap(0.5))
        expect.true(
            middle > max(ends) + 0.1 or middle < min(ends) - 0.1,
            "The palette's middle colour is neither lighter nor darker than both of its ends, so it reads as a sequential "
            "palette, not a diverging one.",
        )
    finally:
        plt.close(fig)


@check(
    "Every cell is annotated with its correlation to two decimal places",
    category="quality",
    concept="ds.heatmaps",
    feedback="`annot=True, fmt=\".2f\"` writes each correlation in its cell. Two decimals are plenty: a correlation "
    "estimated from three years of daily returns is not known more precisely than that.",
)
def annotated(s):
    returns = reference()
    corr = returns.corr()
    fig, ax, grid = heatmap(s, returns)
    try:
        rows = [t.get_text() for t in sorted(ax.get_yticklabels(), key=lambda t: t.get_position()[1]) if t.get_text()]
        cols = [t.get_text() for t in sorted(ax.get_xticklabels(), key=lambda t: t.get_position()[0]) if t.get_text()]
        y_ticks = sorted(t.get_position()[1] for t in ax.get_yticklabels() if t.get_text())
        x_ticks = sorted(t.get_position()[0] for t in ax.get_xticklabels() if t.get_text())
        found = 0
        for text in ax.texts:
            x, y = text.get_position()
            column = cols[int(np.argmin([abs(x - p) for p in x_ticks]))]
            row = rows[int(np.argmin([abs(y - p) for p in y_ticks]))]
            label = text.get_text().replace("−", "-")
            expect.equal(label, f"{corr.loc[row, column]:.2f}", what=f"the annotation in the cell for {row} and {column}")
            found += 1
        expect.equal(found, corr.size, what="the number of annotated cells")
    finally:
        plt.close(fig)


@check(
    "The heatmap has a title and a colour bar",
    category="quality",
    concept="ds.chart_design",
    feedback="Say what was correlated and over which period in the title, and keep the colour bar, so a reader can "
    "translate colour back into a number.",
)
def furniture(s):
    fig, ax, grid = heatmap(s, reference())
    try:
        title = " ".join([ax.get_title(loc="left"), ax.get_title(), ax.get_title(loc="right"), fig.get_suptitle() or ""])
        expect.true(title.strip(), "The heatmap needs a title.")
        expect.true(getattr(grid, "colorbar", None) is not None or len(fig.axes) > 1, "The heatmap needs its colour bar.")
    finally:
        plt.close(fig)
