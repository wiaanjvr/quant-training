import math

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from qcheck import check, expect, short


def reference(cf, g, r, tg, n):
    """Plain-Python DCF, one valuation at a time."""
    if r <= tg:
        return math.nan
    total = 0.0
    flow = cf
    for year in range(1, n + 1):
        flow *= 1 + g
        total += flow / (1 + r) ** year
    return total + flow * (1 + tg) / (r - tg) / (1 + r) ** n


WACCS = [0.075, 0.08, 0.085, 0.09, 0.095]
GROWTHS = [0.02, 0.025, 0.03, 0.035, 0.04]


@check("dcf_value: Aldermoor's base case is about USD 5,546m", concept="val.terminal_growth",
       feedback="Grow the cash flow first: year one's flow is `cash_flow * (1 + growth)`. The terminal value at "
       "year five is the year-five flow times `(1 + terminal_growth) / (wacc - terminal_growth)`, and it is "
       "discounted by `(1 + wacc) ** years`, like the year-five flow itself.")
def base_case(s):
    actual = s.call("dcf_value", 260.0, 0.06, 0.085, 0.03, 5)
    expect.close(actual, reference(260.0, 0.06, 0.085, 0.03, 5), rel=1e-9, what="dcf_value(260.0, 0.06, 0.085, 0.03, 5)")


@check("dcf_value broadcasts: a column of rates and a row of growth rates give a grid", concept="ds.numpy_broadcasting",
       feedback="With `wacc` of shape (3, 1) and `terminal_growth` of shape (1, 2), every operation should keep "
       "that shape. The sum over the forecast years needs its own axis: put the years on a new last axis "
       "(`r[..., None]`) and sum over it, rather than letting the years collide with the grid's axes.")
def broadcasts(s):
    r = np.array([[0.07], [0.08], [0.10]])
    g = np.array([[0.02, 0.035]])
    actual = np.asarray(s.call("dcf_value", 150.0, 0.04, r, g, 4))
    expect.true(actual.shape == (3, 2), f"`dcf_value(150.0, 0.04, wacc of shape (3, 1), growth of shape (1, 2), 4)` should have shape (3, 2), but it has shape {actual.shape}.")
    for i in range(3):
        for j in range(2):
            expect.close(actual[i, j], reference(150.0, 0.04, r[i, 0], g[0, j], 4), rel=1e-9, what=f"dcf_value(...)[{i}, {j}]")


@check("dcf_value is NaN where the WACC is not above terminal growth", category="edge", concept="val.terminal_growth",
       feedback="A perpetuity growing at or above its discount rate never converges. Use "
       "`np.where(wacc > terminal_growth, value, np.nan)`; a division by zero or by a negative number gives "
       "infinity or a negative value, not 'no value'.")
def diverges(s):
    single = s.call("dcf_value", 100.0, 0.05, 0.04, 0.04, 3)
    expect.true(bool(np.isnan(single)), f"`dcf_value(100.0, 0.05, 0.04, 0.04, 3)` should be NaN, but it is {short(single)}.")
    row = np.asarray(s.call("dcf_value", 100.0, 0.05, np.array([0.03, 0.06]), 0.04, 3))
    expect.true(bool(np.isnan(row[0])) and not np.isnan(row[1]),
                f"`dcf_value(100.0, 0.05, np.array([0.03, 0.06]), 0.04, 3)` should be [nan, a value], but it is {short(row)}.")


@check("A one-year forecast and a flat perpetuity", category="edge", concept="val.terminal_growth",
       feedback="With no growth at all the whole stream is a level perpetuity worth `cash_flow / wacc`. With one "
       "forecast year, the single flow and the terminal value are both discounted by one year.")
def short_and_flat(s):
    expect.close(s.call("dcf_value", 100.0, 0.0, 0.08, 0.0, 5), 100.0 / 0.08, rel=1e-9, what="dcf_value(100.0, 0.0, 0.08, 0.0, 5)")
    expect.close(s.call("dcf_value", 100.0, 0.10, 0.09, 0.02, 1), reference(100.0, 0.10, 0.09, 0.02, 1), rel=1e-9,
                 what="dcf_value(100.0, 0.10, 0.09, 0.02, 1)")


def grid_of(s, waccs, growths):
    what = f"value_grid(260.0, 0.06, {waccs}, {growths}, 5, 180.70, 66.1207)"
    grid = s.call("value_grid", 260.0, 0.06, np.array(waccs), np.array(growths), 5, 180.70, 66.1207)
    expect.is_type(grid, pd.DataFrame, what=what)
    expect.true(grid.shape == (len(waccs), len(growths)),
                f"`{what}` should have {len(waccs)} rows and {len(growths)} columns, but it has shape {grid.shape}.")
    expect.true(grid.index.name == "wacc" and grid.columns.name == "terminal_growth",
                f"`{what}` should have its index named \"wacc\" and its columns named \"terminal_growth\", but they "
                f"are named {short(grid.index.name)} and {short(grid.columns.name)}.")
    expect.true(np.allclose(np.asarray(grid.index, dtype=float), waccs) and np.allclose(np.asarray(grid.columns, dtype=float), growths),
                f"`{what}` should be indexed by the discount rates and have the terminal growth rates as columns.")
    return grid, what


@check("value_grid: Aldermoor's twenty-five values per share", concept="val.sensitivity_tables",
       feedback="Each cell is the enterprise value for that pair, less net debt, over shares. Rates go down the "
       "rows and terminal growth across the columns; transposing the grid swaps them.")
def aldermoor(s):
    grid, what = grid_of(s, WACCS, GROWTHS)
    for r in WACCS:
        for g in GROWTHS:
            expect.close(grid.loc[r, g], (reference(260.0, 0.06, r, g, 5) - 180.70) / 66.1207, rel=1e-9,
                         what=f"{what}.loc[{r}, {g}]")


@check("value_grid leaves diverging cells empty", category="edge", concept="val.sensitivity_tables")
def grid_nan(s):
    grid, what = grid_of(s, [0.03, 0.05], [0.02, 0.04])
    expect.true(bool(np.isnan(grid.loc[0.03, 0.04])) and not np.isnan(grid.loc[0.05, 0.04]),
                f"In `{what}`, the cell at a WACC of 0.03 and growth of 0.04 should be NaN and the others values.")


@check("value_grid is built by broadcasting, without a Python loop", category="quality", concept="ds.numpy_broadcasting",
       feedback="Pass the rates as a column (`waccs[:, None]`) and the growth rates as a row "
       "(`terminal_growths[None, :]`) to one call of `dcf_value`. A loop over cells is the spreadsheet again.")
def no_loop(s):
    expect.true(not s.uses_loop(within="value_grid") and not s.uses_comprehension(within="value_grid"),
                "`value_grid` contains a loop or a comprehension.")


@check("Aldermoor's grid is drawn as a heatmap", category="quality", concept="ds.heatmaps",
       feedback="Draw the grid with `seaborn.heatmap(grid, center=66.43, cmap=...)` or `plt.imshow`, at the top "
       "level of your file so that it runs with the rest of your code.")
def heatmap(s):
    found = False
    for number in plt.get_fignums():
        for ax in plt.figure(number).axes:
            if ax.images or any(type(c).__name__ == "QuadMesh" for c in ax.collections):
                found = True
    expect.true(found, "No heatmap was drawn: no figure contains an image or a coloured mesh.")
