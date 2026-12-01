import re

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure

from qcheck import CheckFailed, check, expect, short

TOO_PRECISE = re.compile(r"\d\.\d{2,}")


def chart(s, years, gross_rate, fee):
    fig = s.call("fee_drag_chart", years, gross_rate, fee)
    if not isinstance(fig, Figure):
        raise CheckFailed(
            f"`fee_drag_chart({years}, {gross_rate}, {fee})` should return the Figure, but it returned {short(fig)}."
        )
    axes = fig.axes
    if len(axes) != 1:
        plt.close(fig)
        raise CheckFailed(f"The figure should have one panel; it has {len(axes)}.")
    return fig, axes[0]


def line_for(ax, values, label):
    want = np.asarray(values, dtype=float)
    for line in ax.lines:
        got = np.asarray(line.get_ydata(), dtype=float)
        if got.shape == want.shape and np.allclose(got, want, rtol=1e-9):
            if line.get_label() != label:
                raise CheckFailed(f"The line ending at {want[-1]:.1f} should be labelled {label!r}, not {line.get_label()!r}.")
            return line
    raise CheckFailed(f"No line shows the {label.lower()} values, starting at 100 and ending at {want[-1]:.1f}.")


@check(
    "Two lines, before and after fees, over years 0 to `years`",
    concept="ds.matplotlib_basics",
    feedback="Both lines start at 100 in year 0. After fees, each year multiplies the value by "
    "`(1 + gross_rate) * (1 - fee)`: the fee is taken from the value at the end of each year.",
)
def two_lines(s):
    fig, ax = chart(s, 30, 0.07, 0.01)
    try:
        t = np.arange(31)
        before = line_for(ax, 100 * 1.07**t, "Before fees")
        line_for(ax, 100 * (1.07 * 0.99) ** t, "After fees")
        expect.true(np.allclose(np.asarray(before.get_xdata(), dtype=float), t), "The x values should be the years 0, 1, ..., 30.")
    finally:
        plt.close(fig)


@check(
    "The y-axis is logarithmic",
    concept="ds.chart_design",
    feedback="Over decades a linear axis makes the same percentage look bigger every year, so a steady fee "
    "looks like a late surprise. `ax.set_yscale(\"log\")` draws equal percentages at equal heights.",
)
def log_axis(s):
    fig, ax = chart(s, 30, 0.07, 0.01)
    try:
        expect.true(ax.get_yscale() == "log", f"The y-axis scale is {ax.get_yscale()!r}; it should be 'log'.")
    finally:
        plt.close(fig)


@check(
    "Labels, a legend, and the final values in the title to one decimal place",
    category="quality",
    concept="ds.chart_design",
    feedback="Name both axes, add a legend, and build the title from the two final values with `:.1f`.",
)
def labelled(s):
    fig, ax = chart(s, 25, 0.05, 0.015)
    try:
        title = " ".join([ax.get_title(loc="left"), ax.get_title(), ax.get_title(loc="right"), fig.get_suptitle() or ""])
        for value in (100 * 1.05**25, 100 * (1.05 * 0.985) ** 25):
            shown = re.search(r"(?<![\d.])" + re.escape(f"{value:.1f}") + r"(?![\d])", title)
            expect.true(shown is not None, f"The title should state {value:.1f}; it reads {title.strip()!r}.")
        expect.true(not TOO_PRECISE.search(title), f"The title shows more than one decimal place: {title.strip()!r}.")
        expect.true(ax.get_xlabel().strip() and ax.get_ylabel().strip(), "Both axes need labels.")
        expect.true(ax.get_legend() is not None, "Add a legend with `ax.legend()`.")
    finally:
        plt.close(fig)


@check("With no fee the two lines are the same", category="edge", concept="ds.matplotlib_basics")
def no_fee(s):
    fig, ax = chart(s, 10, 0.04, 0.0)
    try:
        want = 100 * 1.04 ** np.arange(11)
        same = [
            line.get_label() for line in ax.lines
            if np.asarray(line.get_ydata(), dtype=float).shape == want.shape
            and np.allclose(np.asarray(line.get_ydata(), dtype=float), want, rtol=1e-9)
        ]
        expect.equal(sorted(same), ["After fees", "Before fees"], what="the labels of the lines showing 100 grown at 4% for 10 years")
    finally:
        plt.close(fig)
