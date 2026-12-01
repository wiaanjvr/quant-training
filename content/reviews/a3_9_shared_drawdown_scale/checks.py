import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter

from qcheck import CheckFailed, check, expect, short

DATES = pd.bdate_range("2024-01-08", periods=8)
TWO = pd.DataFrame(
    {
        "Hartwell": [0.0, -0.02, -0.05, -0.08, -0.04, 0.0, -0.01, -0.03],
        "Lindqvist": [0.0, -0.06, -0.15, -0.31, -0.22, -0.18, -0.12, -0.09],
    },
    index=DATES,
)
THREE = TWO.assign(Ashworth=[0.0, 0.0, -0.01, -0.02, -0.12, -0.06, -0.03, 0.0])


def panels(s, drawdowns):
    fig = s.call("side_by_side", drawdowns)
    if not isinstance(fig, Figure):
        raise CheckFailed(f"`side_by_side(drawdowns)` should return the Figure, but it returned {short(fig)}.")
    axes = sorted(fig.axes, key=lambda ax: ax.get_position().x0)
    if len(axes) != len(drawdowns.columns):
        plt.close(fig)
        raise CheckFailed(f"There should be one panel per column, {len(drawdowns.columns)}, but the figure has {len(axes)}.")
    return fig, axes


def shows(ax, values):
    """The values (in percent) appear as a line or as the edge of a shaded area."""
    targets = [np.asarray(values, dtype=float)]
    formatter = ax.yaxis.get_major_formatter()
    if isinstance(formatter, PercentFormatter) and abs(formatter.xmax - 1) < 1e-12:
        targets.append(targets[0] / 100)
    for want in targets:
        ys = [np.asarray(line.get_ydata(), dtype=float) for line in ax.lines]
        ys += [np.concatenate([p.vertices[:, 1] for p in c.get_paths()]) for c in ax.collections if c.get_paths()]
        for got in ys:
            if got.size and all(np.isclose(got, value, atol=1e-6).any() for value in want):
                return True
    return False


def title_of(ax):
    return " ".join([ax.get_title(loc="left"), ax.get_title(), ax.get_title(loc="right")])


@check(
    "One panel per column, side by side, sharing one y-axis",
    concept="ds.subplots",
    feedback="`plt.subplots(1, n, sharey=True)` puts `n` panels in a row on one y scale. Without `sharey`, "
    "each panel stretches to its own worst point and a fall of 8% looks as deep as a fall of 31%.",
)
def shared(s):
    fig, axes = panels(s, TWO)
    try:
        left, right = axes
        expect.true(left.get_position().y0 == right.get_position().y0 or abs(left.get_position().y0 - right.get_position().y0) < 0.05,
                    "The panels should sit side by side, in one row.")
        expect.true(left.get_shared_y_axes().joined(left, right), "The panels do not share their y-axis. Pass `sharey=True`.")
        expect.true(left.get_ylim() == right.get_ylim(), "The two panels show different y ranges.")
    finally:
        plt.close(fig)


@check(
    "Each panel shows its own column in percent, titled with the column name",
    concept="ds.chart_design",
    feedback="Panel `i` belongs to column `i`: shade `drawdowns[column] * 100` down to zero and title the panel "
    "with the column name, so nobody has to guess which family is which.",
)
def each_panel(s):
    fig, axes = panels(s, TWO)
    try:
        for ax, column in zip(axes, TWO.columns):
            expect.true(column in title_of(ax), f"The panel for {column!r} should be titled with its name; its title is {title_of(ax).strip()!r}.")
            expect.true(shows(ax, TWO[column] * 100), f"The {column!r} panel does not show `drawdowns[{column!r}] * 100`.")
            expect.true(ax.collections, f"The {column!r} panel should shade the drawdown with `fill_between`.")
        expect.true("%" in axes[0].get_ylabel(), f"The left panel's y label should give the unit; it is {axes[0].get_ylabel()!r}.")
    finally:
        plt.close(fig)


@check(
    "Three portfolios make three panels, and every panel reaches the deepest fall",
    category="edge",
    concept="ds.subplots",
    feedback="Build the number of panels from the number of columns, not a fixed two. With a shared axis every "
    "panel runs down to the deepest fall of any portfolio.",
)
def three(s):
    fig, axes = panels(s, THREE)
    try:
        for ax, column in zip(axes, THREE.columns):
            expect.true(shows(ax, THREE[column] * 100), f"The {column!r} panel does not show its drawdown in percent.")
            expect.true(ax.get_ylim()[0] <= -31.0 + 1e-9, f"The {column!r} panel does not reach the deepest fall, -31%.")
    finally:
        plt.close(fig)
