import math

import pandas as pd
from qcheck import check, expect


def value_on(s, name, day):
    """The value of a Series variable on one date, or a readable failure."""
    series = s.var(name)
    expect.true(isinstance(series, pd.Series), f"`{name}` should be a pandas Series, one value per date")
    try:
        value = float(series.loc[day])
    except (KeyError, TypeError, ValueError):
        expect.true(False, f"`{name}` has no value for {day}")
    expect.true(not math.isnan(value), f"`{name}` is missing on {day}")
    return value


@check("the z-scores of SBT's returns, on the day out of the bad price")
def e1(s):
    expect.true(abs(value_on(s, "z", "2025-12-12") - (-1.56)) < 0.05, "`z` should be (sbt - sbt.mean()) / sbt.std()")


@check("the robust scores of SBT's returns")
def e2(s):
    expect.true(
        abs(value_on(s, "robust", "2025-12-12") - (-61.3)) < 0.5,
        "`robust` should be (sbt - centre) / (1.4826 * mad), with the median as centre",
    )


@check("the closes after both November moves compared with the closes before them")
def e3(s):
    expect.close(s.var("qln_back"), 103.95 / 104.50 - 1, tol=1e-4, what="qln_back")
    expect.close(s.var("cfa_back"), 6.21 / 10.41 - 1, tol=1e-4, what="cfa_back")


@check("Crestfall's returns winsorised at the 5th and 95th percentiles")
def e4(s):
    expect.true(abs(value_on(s, "clipped", "2026-11-19") - (-0.0715)) < 0.001, "`clipped` should be cfa clipped at its 5% and 95% quantiles")
