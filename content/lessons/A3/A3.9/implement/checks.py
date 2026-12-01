import csv

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter

from qcheck import CheckFailed, check, expect, short

DATES = pd.bdate_range("2025-01-06", periods=8)
GROWTH = pd.DataFrame(
    {
        "Model": [100.0, 104.0, 99.0, 96.0, 101.0, 108.0, 103.0, 107.0],
        "Index": [100.0, 102.0, 103.0, 98.0, 100.0, 105.0, 106.0, 110.0],
    },
    index=DATES,
)
RISING = pd.DataFrame(
    {
        "Model": [100.0, 103.0, 106.0, 110.0, 113.0, 115.0, 118.0, 121.0],
        "Index": [100.0, 104.0, 107.0, 111.0, 112.0, 116.0, 120.0, 124.0],
    },
    index=DATES,
)
CORE = ["ABE", "ALD", "BMH", "BSA", "EMW", "FEL", "IRA", "LDR", "NGB", "TMH"]


def reference_drawdown(frame):
    """Independent reference: walk each column keeping the running peak."""
    out = {}
    for column in frame.columns:
        peak, values = -np.inf, []
        for level in frame[column]:
            peak = max(peak, level)
            values.append(level / peak - 1)
        out[column] = values
    return pd.DataFrame(out, index=frame.index)


def title_of(ax):
    """The house style puts titles on the left, so read all three title positions."""
    return " ".join(t for t in (ax.get_title(loc="left"), ax.get_title(), ax.get_title(loc="right")) if t)


def chart(s, growth, drawdowns):
    fig = s.call("committee_chart", growth, drawdowns)
    if not isinstance(fig, Figure):
        raise CheckFailed(
            f"`committee_chart(growth, drawdowns)` should return the Figure it drew on, but it returned "
            f"{short(fig)} ({type(fig).__name__}). End the function with `return fig`."
        )
    axes = [ax for ax in fig.axes if ax.get_label() != "<colorbar>"]
    if len(axes) != 2:
        plt.close(fig)
        raise CheckFailed(
            f"The figure should have exactly two panels, but it has {len(axes)}. "
            "`plt.subplots(2, 1, ...)` makes two, stacked one above the other."
        )
    top, bottom = sorted(axes, key=lambda ax: ax.get_position().y0, reverse=True)
    return fig, top, bottom


def matching_lines(ax, values, tol=1e-6):
    want = np.asarray(values, dtype=float)
    found = []
    for line in ax.lines:
        got = np.asarray(line.get_ydata(), dtype=float)
        if got.shape == want.shape and np.allclose(got, want, atol=tol):
            found.append(line)
    return found


def percent_lines(ax, values):
    """Lines showing `values` (decimals) in percent: multiplied by 100, or decimals under a PercentFormatter."""
    found = matching_lines(ax, np.asarray(values, dtype=float) * 100)
    formatter = ax.yaxis.get_major_formatter()
    if not found and isinstance(formatter, PercentFormatter) and abs(formatter.xmax - 1) < 1e-12:
        found = matching_lines(ax, values)
    return found


@check("growth_of_100 rebases a Series so that it starts at 100", concept="fin.compounding")
def rebase_series(s):
    levels = pd.Series([50.0, 55.0, 45.0, 60.0], index=DATES[:4])
    result = s.call("growth_of_100", levels)
    expect.true(isinstance(result, pd.Series), f"`growth_of_100(levels)` should return a Series, but it returned {short(result)}.")
    expect.seq_close(list(result), [100.0, 110.0, 90.0, 120.0], tol=1e-9, what="growth_of_100(pd.Series([50.0, 55.0, 45.0, 60.0]))")
    expect.true(result.index.equals(levels.index), "`growth_of_100` should keep the dates as the index.")


@check(
    "growth_of_100 rebases every column of a DataFrame and leaves its input unchanged",
    category="edge",
    concept="fin.compounding",
    feedback="`100 * levels / levels.iloc[0]` divides each column by its own first value, because pandas lines "
    "the first row up with the columns. It builds a new object, so `levels` itself is untouched.",
)
def rebase_frame(s):
    levels = pd.DataFrame({"A": [20.0, 25.0, 18.0], "B": [400.0, 380.0, 440.0]}, index=DATES[:3])
    before = levels.copy()
    result = s.fn("growth_of_100")(levels)
    expect.true(isinstance(result, pd.DataFrame), f"`growth_of_100(frame)` should return a DataFrame, but it returned {short(result)}.")
    expect.equal(list(result.columns), ["A", "B"], what="list(growth_of_100(frame).columns)")
    expect.seq_close(list(result["A"]), [100.0, 125.0, 90.0], tol=1e-9, what='growth_of_100(frame)["A"]')
    expect.seq_close(list(result["B"]), [100.0, 95.0, 110.0], tol=1e-9, what='growth_of_100(frame)["B"]')
    try:
        pd.testing.assert_frame_equal(levels, before)
    except AssertionError:
        raise CheckFailed("`growth_of_100` changed the DataFrame it was given. Return a new one instead.") from None


@check(
    "drawdown is a decimal measured from the running peak",
    concept="fin.drawdown",
    feedback="The drawdown compares each level with the highest level so far, not with the first level: "
    "`levels / levels.cummax() - 1`. It is a decimal: a fall of a quarter is -0.25, not -25. And it does not "
    "depend on the starting level: the same prices give the same drawdown whether or not they are rebased to 100.",
)
def drawdown_series(s):
    levels = pd.Series([100.0, 120.0, 90.0, 132.0, 66.0], index=DATES[:5])
    result = s.call("drawdown", levels)
    expect.seq_close(list(result), [0.0, 0.0, -0.25, 0.0, -0.5], tol=1e-9, what="drawdown(pd.Series([100.0, 120.0, 90.0, 132.0, 66.0]))")
    prices = pd.Series([40.48, 44.1, 39.7, 47.2, 41.0, 49.9], index=DATES[:6])
    expected = list(reference_drawdown(prices.to_frame("A"))["A"])
    expect.seq_close(list(s.call("drawdown", prices)), expected, tol=1e-9, what="drawdown(prices)")
    expect.seq_close(list(s.call("drawdown", prices * 100 / 40.48)), expected, tol=1e-9, what="drawdown(growth of 100 of the same prices)")


@check(
    "drawdown works column by column, is never positive, and leaves its input unchanged",
    category="edge",
    concept="fin.drawdown",
    feedback="`cummax()` on a DataFrame keeps a running peak for each column separately. A level can equal its "
    "peak but never exceed it, so no drawdown is above zero.",
)
def drawdown_frame(s):
    levels = pd.DataFrame({"A": [10.0, 8.0, 12.0, 9.0], "B": [5.0, 6.0, 3.0, 6.0]}, index=DATES[:4])
    before = levels.copy()
    result = s.fn("drawdown")(levels)
    expect.true(isinstance(result, pd.DataFrame), f"`drawdown(frame)` should return a DataFrame, but it returned {short(result)}.")
    expect.seq_close(list(result["A"]), [0.0, -0.2, 0.0, -0.25], tol=1e-9, what='drawdown(frame)["A"]')
    expect.seq_close(list(result["B"]), [0.0, 0.0, -0.5, 0.0], tol=1e-9, what='drawdown(frame)["B"]')
    expect.true(bool((result.to_numpy() <= 1e-12).all()), "A drawdown above zero means a level higher than its own running peak.")
    try:
        pd.testing.assert_frame_equal(levels, before)
    except AssertionError:
        raise CheckFailed("`drawdown` changed the DataFrame it was given. Return a new one instead.") from None


@check(
    "committee_chart returns a figure with two panels on one date axis",
    concept="ds.subplots",
    feedback="`fig, (top, bottom) = plt.subplots(2, 1, sharex=True, ...)` makes both panels and ties their x "
    "scales together, so a date sits at the same place in each. The function must end with `return fig`.",
)
def two_panels(s):
    fig, top, bottom = chart(s, GROWTH, reference_drawdown(GROWTH))
    try:
        expect.true(
            top.get_shared_x_axes().joined(top, bottom),
            "The two panels do not share their x-axis. Pass `sharex=True` to `plt.subplots`.",
        )
    finally:
        plt.close(fig)


@check(
    "The top panel draws each growth column, labelled, with a legend and a line at 100",
    concept="ds.matplotlib_basics",
    feedback="Call `top.plot(growth.index, growth[column], label=column)` once for each column, then "
    "`top.legend()`. The reference line is `top.axhline(100, ...)`: it marks the common starting point.",
)
def growth_panel(s):
    fig, top, bottom = chart(s, GROWTH, reference_drawdown(GROWTH))
    try:
        for column in GROWTH.columns:
            lines = matching_lines(top, GROWTH[column])
            expect.true(lines, f'The top panel has no line showing `growth["{column}"]`. Plot each column of `growth` on `top`.')
            expect.true(
                any(line.get_label() == column for line in lines),
                f'The line for `growth["{column}"]` is not labelled "{column}". Pass `label=column` to `plot`.',
            )
        expect.true(top.get_legend() is not None, "The top panel has no legend. Call `top.legend()` after the lines are drawn.")
        flat_at_100 = [
            line for line in top.lines
            if len(np.unique(np.asarray(line.get_ydata(), dtype=float))) == 1 and float(np.asarray(line.get_ydata(), dtype=float)[0]) == 100.0
        ]
        expect.true(flat_at_100, "The top panel has no reference line at 100. Add `top.axhline(100, linewidth=0.8, color=\"#6E7885\")`.")
    finally:
        plt.close(fig)


@check(
    "The bottom panel draws each drawdown in percent and shades the first one down to zero",
    concept="ds.matplotlib_basics",
    feedback="The drawdowns arrive as decimals; a chart labelled in percent must show `drawdowns[column] * 100`. "
    "`bottom.fill_between(drawdowns.index, drawdowns[first] * 100, 0, alpha=0.3)` fills the area between the "
    "first column's drawdown and zero.",
)
def drawdown_panel(s):
    drawdowns = reference_drawdown(GROWTH)
    fig, top, bottom = chart(s, GROWTH, drawdowns)
    try:
        for column in drawdowns.columns:
            if not percent_lines(bottom, drawdowns[column]):
                if matching_lines(bottom, drawdowns[column]):
                    raise CheckFailed(
                        f'The bottom panel shows `drawdowns["{column}"]` as decimals (its deepest point is drawn at '
                        f"{drawdowns[column].min():.3f}, not {drawdowns[column].min() * 100:.1f}) under a label that "
                        "says percent. Multiply by 100 when you plot it."
                    )
                raise CheckFailed(f'The bottom panel has no line showing `drawdowns["{column}"] * 100`.')
        expect.true(bottom.collections, "The bottom panel has no shaded area. Use `bottom.fill_between(...)` for the first column.")
        deepest = float(drawdowns["Model"].min()) * 100
        filled = False
        for collection in bottom.collections:
            ys = np.concatenate([np.asarray(path.vertices[:, 1], dtype=float) for path in collection.get_paths()] or [np.array([])])
            if ys.size and abs(np.nanmin(ys) - deepest) < 1e-6 and abs(np.nanmax(ys)) < 1e-6:
                filled = True
        expect.true(
            filled,
            "The shaded area should run from the first column's drawdown, in percent, up to zero. "
            f"Its deepest point should be {deepest:.2f}.",
        )
    finally:
        plt.close(fig)


@check(
    "Both panels say what they show, with units",
    category="quality",
    concept="ds.chart_design",
    feedback="A committee member should know what a line means without asking: a title, a y label that names "
    "the measure, and the unit. Drawdown is shown in percent, so its label must say so.",
)
def labels(s):
    fig, top, bottom = chart(s, GROWTH, reference_drawdown(GROWTH))
    try:
        title = title_of(top) or (fig.get_suptitle() or "")
        expect.true(title.strip(), "The top panel has no title. Use `top.set_title(\"Growth of 100, price return in USD\")`.")
        expect.true("100" in top.get_ylabel(), f"The top y label should name the measure, value of 100 invested; it is {top.get_ylabel()!r}.")
        expect.true("%" in bottom.get_ylabel(), f"The bottom y label should give the unit, percent; it is {bottom.get_ylabel()!r}.")
    finally:
        plt.close(fig)


@check(
    "The axes are left to include the base of 100 and the zero line",
    category="edge",
    concept="ds.chart_design",
    feedback="When both series only rise, a hand-set axis that starts above 100 hides the common starting "
    "point, and a drawdown axis that stops below zero hides the line everything falls from. Leave the "
    "limits to matplotlib, which includes every value drawn, the reference line at 100 among them.",
)
def honest_axes(s):
    fig, top, bottom = chart(s, RISING, reference_drawdown(RISING))
    try:
        low, high = top.get_ylim()
        expect.true(low <= 100 <= high, f"The top panel's y-axis runs from {low:.1f} to {high:.1f}, so it hides 100, where both lines start.")
        expect.true(high >= RISING.to_numpy().max(), "The top panel's y-axis cuts off the highest values.")
        low, high = bottom.get_ylim()
        expect.true(low <= 0 <= high, f"The drawdown panel's y-axis runs from {low:.2f} to {high:.2f}, so it hides zero.")
    finally:
        plt.close(fig)


@check(
    "growth: the model and the index from the files, both starting at 100",
    category="numerical",
    concept="fin.compounding",
    feedback="`growth` should be the DataFrame the scratch area builds: the model's growth of 100 (each share "
    "rebased, weighted 10% each and added up) beside the index rebased with the same function.",
)
def real_growth(s):
    growth = s.var("growth")
    expect.true(isinstance(growth, pd.DataFrame), f"`growth` should be a DataFrame, but it is {short(growth)}.")
    expect.equal(list(growth.columns), ["Core Equity", "Index"], what="list(growth.columns)")
    closes = {}
    with open("prices.csv", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["ticker"] in CORE:
                closes.setdefault(row["ticker"], []).append(float(row["close"]))
    with open("index.csv", encoding="utf-8", newline="") as handle:
        levels = [float(row["level"]) for row in csv.DictReader(handle)]
    model_end = sum(0.10 * 100 * series[-1] / series[0] for series in closes.values())
    index_end = 100 * levels[-1] / levels[0]
    expect.equal(len(growth), len(levels), what="len(growth)")
    expect.seq_close(list(growth.iloc[0]), [100.0, 100.0], tol=1e-9, what="growth.iloc[0]")
    expect.close(float(growth["Core Equity"].iloc[-1]), model_end, tol=1e-6, what='growth["Core Equity"].iloc[-1]')
    expect.close(float(growth["Index"].iloc[-1]), index_end, tol=1e-6, what='growth["Index"].iloc[-1]')
    expect.close(round(model_end, 2), 111.63, tol=0.005, what="the model's growth of 100 on 30 October 2026")
