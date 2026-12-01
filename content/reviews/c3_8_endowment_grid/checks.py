import math

import numpy as np

from qcheck import check, expect, short


def reference(grant, r, g):
    return grant / (r - g) if r > g else math.nan


@check("The trustees' grid: every return paired with every growth rate", concept="val.sensitivity_tables",
       feedback="Returns run down the rows and growth rates across the columns. A grid of the wrong shape, or "
       "with rows and columns swapped, pairs the wrong assumptions.")
def grid(s):
    returns, growths = [0.05, 0.06], [0.02, 0.03, 0.04]
    actual = np.asarray(s.call("funding_grid", 250_000, returns, growths), dtype=float)
    expect.true(actual.shape == (2, 3), f"`funding_grid(250_000, {returns}, {growths})` should have shape (2, 3), but it has {actual.shape}.")
    for i, r in enumerate(returns):
        for j, g in enumerate(growths):
            expect.close(actual[i, j], reference(250_000, r, g), rel=1e-9, what=f"funding_grid(...)[{i}, {j}]")


@check("Cells where the return is not above growth are NaN", category="edge", concept="val.sensitivity_tables",
       feedback="A grant growing as fast as the money funding it can never be funded. `np.where(r > g, ..., np.nan)` "
       "marks those cells instead of letting a division by zero or by a negative number through.")
def no_value(s):
    actual = np.asarray(s.call("funding_grid", 100.0, [0.03, 0.04], [0.03, 0.05]), dtype=float)
    expect.true(bool(np.isnan(actual[0, 0]) and np.isnan(actual[0, 1]) and np.isnan(actual[1, 1])) and not np.isnan(actual[1, 0]),
                f"`funding_grid(100.0, [0.03, 0.04], [0.03, 0.05])` should be NaN except where the return is 0.04 and "
                f"growth 0.03, but it is {short(actual)}.")


@check("Built by broadcasting, without a loop", category="quality", concept="val.sensitivity_tables",
       feedback="Give the returns shape (n, 1) and the growth rates shape (1, m); one expression then fills the grid.")
def no_loop(s):
    expect.true(not s.uses_loop(within="funding_grid") and not s.uses_comprehension(within="funding_grid"),
                "`funding_grid` contains a loop or a comprehension.")
