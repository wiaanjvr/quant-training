import numpy as np

from qcheck import check, expect

MONTH_END_DRAWDOWN = -0.1555


def _axes(s, name):
    ax = s.var(name)
    expect.true(hasattr(ax, "get_ylim") and hasattr(ax, "lines"), f"`{name}` should still be the Axes the chart is drawn on")
    return ax


@check("the whole record on a fair axis")
def e1(s):
    ax = _axes(s, "ax")
    expect.true(ax.lines, "draw the model on `ax`")
    values = np.asarray(ax.lines[0].get_ydata(), dtype=float)
    expect.true(len(values) > 700, "set `start` to \"2023-11-01\" so the chart covers the whole record")
    low, high = ax.get_ylim()
    expect.true(low <= np.nanmin(values) and high >= np.nanmax(values), "delete the `set_ylim` line so the axis shows every value")


@check("drawdown measured on month-end values")
def e2(s):
    monthly = s.var("monthly_drawdown")
    expect.true(hasattr(monthly, "min"), "`monthly_drawdown` should be a Series of month-end drawdowns")
    expect.close(float(monthly.min()), MONTH_END_DRAWDOWN, tol=0.002, what="monthly_drawdown.min()")


@check("the long history on a log axis")
def e3(s):
    ax2 = _axes(s, "ax2")
    expect.true(ax2.get_yscale() == "log", "call `ax2.set_yscale(\"log\")`")
