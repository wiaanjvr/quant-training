import math

import numpy as np

from qcheck import check, expect


@check("The limit is three quarters of the median, rounded down to the tick", concept="val.margin_of_safety",
       feedback="The median of 80, 96, 104 and 130 is 100, so the most the family pays is 75.00. Use the median, "
       "not the mean, and multiply by one minus the margin.")
def basic(s):
    expect.close(s.call("buy_limit", np.array([80.0, 96.0, 104.0, 130.0]), 0.25, 0.05), 75.0, tol=1e-9,
                 what="buy_limit([80, 96, 104, 130], 0.25, 0.05)")


@check("Rounding goes down, never up", concept="val.false_precision",
       feedback="A target of 77.4251 on a tick of 0.05 is limited at 77.40. Rounding to the nearest tick would give "
       "77.45, above the target, which spends part of the margin.")
def rounds_down(s):
    values = np.array([60.0, 103.2335, 103.2335, 140.0])  # median 103.2335 -> target 77.425125
    expect.close(s.call("buy_limit", values, 0.25, 0.05), 77.40, tol=1e-9, what="buy_limit(values with median 103.2335, 0.25, 0.05)")
    values = np.array([10.0, 41.83, 41.83, 70.0])  # median 41.83 -> target 33.464 at 20%
    expect.close(s.call("buy_limit", values, 0.20, 0.01), math.floor(41.83 * 0.8 * 100) / 100, tol=1e-9,
                 what="buy_limit(values with median 41.83, 0.20, 0.01)")


@check("A target already on the tick stays where it is", category="edge", concept="val.false_precision",
       feedback="75.0 is a multiple of 0.05, so rounding down must leave it where it is. Some quotients that should "
       "be whole numbers come out a hair below (0.3 / 0.1 gives 2.9999999999999996) and floor to one less; "
       "round the quotient to a few decimals before taking the floor.")
def on_tick(s):
    expect.close(s.call("buy_limit", np.array([100.0, 100.0, 100.0]), 0.25, 0.05), 75.0, tol=1e-9,
                 what="buy_limit([100, 100, 100], 0.25, 0.05)")


@check("A margin outside 0 to 1 raises ValueError", category="edge", concept="val.margin_of_safety")
def bad_margin(s):
    expect.raises(ValueError, s.fn("buy_limit"), np.array([100.0]), 25, 0.05, what="buy_limit([100.0], 25, 0.05)")
