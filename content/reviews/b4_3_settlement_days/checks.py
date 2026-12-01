import numpy as np
from scipy import stats

from qcheck import check, expect, short

TRADES = [2.1, 2.4, 1.9, 2.6, 2.2, 3.1, 2.0, 2.3, 2.8, 1.8, 2.5, 2.2, 2.9, 2.4, 2.1]


def reference(days, level):
    x = np.asarray(days, dtype=float)
    low, high = stats.t.interval(level, len(x) - 1, loc=x.mean(), scale=stats.sem(x))
    return x.mean(), low, high


def result(s, days, level, label):
    got = s.call("average_with_range", days, level)
    expect.true(isinstance(got, tuple) and len(got) == 3,
                f"`average_with_range({label})` should return a tuple (mean, low, high), but it returned {short(got)}.")
    return got


@check("The fifteen trades at 95%", concept="stat.confidence_intervals",
       feedback="The interval is the mean plus and minus the t multiplier (14 degrees of freedom) times the sample "
       "standard deviation over the square root of 15.")
def fifteen(s):
    got, ref = result(s, TRADES, 0.95, "trades, 0.95"), reference(TRADES, 0.95)
    for i, name in enumerate(("mean", "low", "high")):
        expect.close(got[i], ref[i], kind="closed_form", what=f"average_with_range(trades, 0.95) {name}")


@check("A tiny sample and another level", category="edge", concept="stat.t_distribution",
       feedback="With four trades the multiplier comes from the t distribution with 3 degrees of freedom, and a 90% "
       "interval uses its 0.95 quantile.")
def tiny(s):
    days = [2.0, 2.6, 1.9, 3.0]
    got, ref = result(s, days, 0.90, "[2.0, 2.6, 1.9, 3.0], 0.90"), reference(days, 0.90)
    expect.close(got[1], ref[1], kind="closed_form", what="average_with_range([2.0, 2.6, 1.9, 3.0], 0.90) low")
    expect.close(got[2], ref[2], kind="closed_form", what="average_with_range([2.0, 2.6, 1.9, 3.0], 0.90) high")


@check("The level defaults to 95%", category="edge", concept="stat.confidence_intervals",
       feedback="Give `level` a default value of 0.95 in the function's signature.")
def default_level(s):
    got = s.call("average_with_range", TRADES)
    ref = reference(TRADES, 0.95)
    expect.close(got[1], ref[1], kind="closed_form", what="average_with_range(trades) low")
