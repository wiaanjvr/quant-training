import math

import numpy as np

from qcheck import check, expect, short


def se(p, n):
    return math.sqrt(p * (1 - p) / n)


@check("The standard error of 3.1% from 2,000 years", concept="prob.monte_carlo_error",
       feedback="Each simulated year is an indicator with variance p(1 - p); the average of n of them has variance "
       "p(1 - p) / n. The standard error is its square root.")
def error(s):
    expect.close(s.call("standard_error", 0.031, 2_000), se(0.031, 2_000), kind="closed_form", what="standard_error(0.031, 2_000)")
    expect.close(s.call("standard_error", 0.5, 2_500), 0.01, kind="closed_form", what="standard_error(0.5, 2_500)")


@check("Years needed for a standard error of a tenth of the estimate", concept="prob.monte_carlo_error",
       feedback="Solve sqrt(p(1 - p) / n) <= relative x p for n: n >= (1 - p) / (p x relative^2), rounded up. The answer "
       "must meet the target, and one year fewer must not.")
def needed(s):
    for p, rel in ((0.031, 0.10), (0.2, 0.06), (0.004, 0.3)):
        n = s.call("paths_for_relative_error", p, rel)
        expect.true(isinstance(n, (int, np.integer)) and not isinstance(n, bool),
                    f"`paths_for_relative_error({p}, {rel})` should be a whole number, but it is {short(n)}.")
        expect.true(se(p, n) <= rel * p and (n == 1 or se(p, n - 1) > rel * p),
                    f"`paths_for_relative_error({p}, {rel})` gave {n}; that is not the smallest n whose standard error is at most {rel} x {p}.")


@check("Rarer events need more paths", category="edge", concept="prob.lln",
       feedback="For the same relative precision, n grows roughly like 1 / p: a probability ten times smaller needs about "
       "ten times as many simulated years.")
def rarer(s):
    common = s.call("paths_for_relative_error", 0.05, 0.1)
    rare = s.call("paths_for_relative_error", 0.005, 0.1)
    expect.true(rare > 9 * common, f"`paths_for_relative_error(0.005, 0.1)` gave {rare} and `paths_for_relative_error(0.05, 0.1)` gave {common}; the rarer event should need about ten times as many.")
