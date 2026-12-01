import math

import numpy as np
import pandas as pd

from qcheck import chart_title, check, expect, short
from fenwick import RATE, slope, value

STEPS = list(10.0 ** -np.arange(1, 14))


def reference(f, x, exact, steps):
    """The checks' own error table, computed with the formulas exactly as written."""
    rows = {}
    for h in steps:
        rows[h] = (abs((f(x + h) - f(x)) / h - exact), abs((f(x + h) - f(x - h)) / (2 * h) - exact))
    return pd.DataFrame.from_dict(rows, orient="index", columns=["forward", "central"])


def deposit(r):
    """GBP 1,000,000 compounded continuously for ten years at rate r: an exact slope of 10 times the value."""
    return 1_000_000 * math.exp(10 * r)


def table_of(s, f, x, exact, steps, label):
    what = f"difference_errors({label})"
    got = s.call("difference_errors", f, x, exact, steps)
    expect.true(isinstance(got, pd.DataFrame), f"`{what}` should return a DataFrame, but it returned {short(got)}.")
    expect.true({"forward", "central"} <= set(got.columns),
                f"`{what}` should have the columns 'forward' and 'central'; it has {list(got.columns)}.")
    expect.true(len(got) == len(steps) and np.allclose(np.asarray(got.index, dtype=float), steps, rtol=1e-12, atol=0),
                f"`{what}` should have one row per step, indexed by the steps in the order given.")
    return got, what


@check(
    "difference_errors: one row per step, two methods",
    concept="calc.numerical_diff",
    feedback="Index the table by the steps you were given, in their order, with one column of absolute errors "
    "per method, named `forward` and `central`.",
)
def shape(s):
    table_of(s, value, RATE, slope(RATE), STEPS, "value, RATE, slope(RATE), steps")
    table_of(s, np.sin, 1.0, math.cos(1.0), [0.1], "np.sin, 1.0, cos(1.0), [0.1]")


@check(
    "Errors at the larger steps, where truncation dominates",
    concept="calc.numerical_diff",
    feedback="Each entry is the distance between an estimate and `exact`: abs((f(x + h) - f(x)) / h - exact) "
    "for the forward column and abs((f(x + h) - f(x - h)) / (2h) - exact) for the central one. Errors are "
    "never negative.",
)
def truncation_values(s):
    for f, x, exact, label in [(value, RATE, slope(RATE), "value, RATE, slope(RATE), steps"),
                               (deposit, 0.04, 10 * deposit(0.04), "deposit, 0.04, ...")]:
        got, what = table_of(s, f, x, exact, STEPS, label)
        want = reference(f, x, exact, STEPS)
        for h in STEPS[:4]:          # 1e-1 to 1e-4: rounding is a negligible part of these errors
            for column in ("forward", "central"):
                expect.close(float(got[column].iloc[STEPS.index(h)]), float(want.loc[h, column]), rel=1e-6,
                             what=f"{what}['{column}'] at h = {h:g}")


@check(
    "Halving a large step halves the forward error and quarters the central one",
    category="numerical",
    concept="calc.numerical_diff",
    feedback="While truncation dominates, the forward error is proportional to h and the central error to h "
    "squared. On a smooth function, going from h = 0.002 to h = 0.001 should divide them by about 2 and 4.",
)
def orders(s):
    got, what = table_of(s, deposit, 0.04, 10 * deposit(0.04), [0.002, 0.001], "deposit, 0.04, ..., [0.002, 0.001]")
    fwd = float(got["forward"].iloc[0] / got["forward"].iloc[1])
    cen = float(got["central"].iloc[0] / got["central"].iloc[1])
    expect.true(1.9 < fwd < 2.1, f"Halving the step divided the forward error by {fwd:.2f}, not about 2.")
    expect.true(3.9 < cen < 4.1, f"Halving the step divided the central error by {cen:.2f}, not about 4.")


@check(
    "At tiny steps rounding takes over and both errors grow",
    category="numerical",
    concept="py.float_precision",
    feedback="At h = 1e-13 the two values of the function agree in their first twelve or so digits, so their "
    "difference keeps only three or four good digits and rounding noise fills the rest, and dividing by a tiny "
    "h magnifies it. A correct table shows errors "
    "at 1e-13 far larger than at 1e-7.",
)
def rounding(s):
    got, what = table_of(s, value, RATE, slope(RATE), STEPS, "value, RATE, slope(RATE), steps")
    for column in ("forward", "central"):
        tiny, middle = float(got[column].iloc[12]), float(got[column].iloc[6])
        expect.true(tiny > 10 * middle, f"In `{what}`, the {column} error at h = 1e-13 ({tiny:.2e}) is not far above the "
                    f"error at h = 1e-7 ({middle:.2e}).")


@check(
    "best_step picks the smallest error for the method asked",
    concept="calc.numerical_diff",
    feedback="Return the index label (the step) of the row with the smallest error in the requested column, "
    "not the error itself and not its position.",
)
def best(s):
    table = pd.DataFrame({"forward": [3e-2, 4e-4, 2e-3, 5e-1], "central": [1e-4, 2e-8, 6e-9, 3e-6]},
                         index=[1e-3, 1e-6, 1e-9, 1e-12])
    expect.close(s.call("best_step", table, "forward"), 1e-6, rel=1e-12, what="best_step(table, 'forward')")
    expect.close(s.call("best_step", table, "central"), 1e-9, rel=1e-12, what="best_step(table, 'central')")


@check(
    "RECOMMENDED: the best bumps for Fenwick Medical",
    concept="calc.numerical_diff",
    feedback="Build the error table for `value` at `RATE` against `slope(RATE)` over the thirteen steps 1e-1 to "
    "1e-13, then take each method's best step. The forward difference is best at a much smaller step than the "
    "central one, because its truncation error falls only in proportion to h.",
)
def recommended(s):
    rec = s.var("RECOMMENDED")
    expect.true(isinstance(rec, dict) and set(rec) == {"forward", "central"},
                f"`RECOMMENDED` should be a dict with the keys 'forward' and 'central', but it is {short(rec)}.")
    want = reference(value, RATE, slope(RATE), STEPS)
    for column in ("forward", "central"):
        step = float(rec[column])
        match = [h for h in STEPS if abs(h - step) <= 1e-12 * h]
        expect.true(bool(match), f"`RECOMMENDED['{column}']` is {step:g}, which is not one of the thirteen steps.")
        error, smallest = float(want.loc[match[0], column]), float(want[column].min())
        expect.true(error <= 3 * smallest, f"`RECOMMENDED['{column}']` is {step:g}, where the {column} error is {error:.2e}; "
                    f"the smallest {column} error over the thirteen steps is {smallest:.2e}.")


@check(
    "error_chart: both methods on log-log axes",
    concept="ds.matplotlib_basics",
    feedback="Return the Figure. Plot each column against the step, label the lines `forward` and `central`, "
    "set both axes to a log scale (errors span fifteen orders of magnitude), and add a title and axis labels.",
)
def chart(s):
    table = reference(value, RATE, slope(RATE), STEPS)
    fig = s.call("error_chart", table)
    expect.true(hasattr(fig, "axes") and fig.axes, f"`error_chart(table)` should return a matplotlib Figure, but it returned {short(fig)}.")
    ax = fig.axes[0]
    expect.true(ax.get_xscale() == "log" and ax.get_yscale() == "log",
                f"The axes are '{ax.get_xscale()}' and '{ax.get_yscale()}'; both should be 'log'.")
    labels = {line.get_label() for line in ax.lines}
    expect.true({"forward", "central"} <= labels, f"The lines should be labelled 'forward' and 'central'; I found {sorted(labels)}.")
    expect.true(bool(chart_title(ax)) and bool(ax.get_xlabel()) and bool(ax.get_ylabel()), "Give the chart a title and label both axes.")
