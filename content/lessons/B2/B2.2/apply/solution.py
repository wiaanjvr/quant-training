# The bump that lied: difference_errors, best_step, error_chart and RECOMMENDED, to Ingrid's specification.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from fenwick import RATE, slope, value


def difference_errors(f, x, exact, steps):
    """Absolute errors of the forward and central differences of f at x, one row per step."""
    forward = [abs((f(x + h) - f(x)) / h - exact) for h in steps]
    central = [abs((f(x + h) - f(x - h)) / (2 * h) - exact) for h in steps]
    return pd.DataFrame({"forward": forward, "central": central}, index=list(steps))


def best_step(errors, method):
    """The step with the smallest error for `method` ('forward' or 'central')."""
    return float(errors[method].idxmin())


def error_chart(errors):
    """Both methods' errors against the step, on log-log axes: truncation on the right, rounding on the left."""
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for column in ("forward", "central"):
        ax.plot(errors.index, errors[column], marker="o", label=column)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("Finite-difference error against step size")
    ax.set_xlabel("step h (absolute bump to the rate)")
    ax.set_ylabel("absolute error, EUR million per unit of rate")
    ax.legend()
    return fig


steps = 10.0 ** -np.arange(1, 14)
table = difference_errors(value, RATE, slope(RATE), steps)
RECOMMENDED = {"forward": best_step(table, "forward"), "central": best_step(table, "central")}
print((table / abs(slope(RATE))).map(lambda e: f"{e:.1e}"))     # relative errors
print("Recommended bumps:", RECOMMENDED)
fig = error_chart(table)
