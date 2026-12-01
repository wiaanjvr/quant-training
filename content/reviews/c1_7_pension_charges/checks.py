import math

from qcheck import check, expect


def grow(amount, g, c, years):
    """Year by year, as the convention reads: grow, then take the charge."""
    value = amount
    for _ in range(years):
        value = value * (1 + g)
        value = value - value * c
    return value


@check("Dev's twenty-five years at both charges", concept="fin.fees",
       feedback="Each year: grow by the gross return, then lose the charge on what is there: ((1 + g)(1 - c)) to the power of the years. Subtracting the charge from the return, (1 + g - c), is a different convention.")
def dev(s):
    result = s.call("charge_gap", 84_000, 0.05, 0.0075, 0.0020, 25)
    expect.true(isinstance(result, tuple) and len(result) == 3, f"`charge_gap(...)` should return (value_now, value_new, gap); it returned {result!r}.")
    now, new, gap = result
    expect.close(now, grow(84_000, 0.05, 0.0075, 25), kind="money", what="value_now")
    expect.close(new, grow(84_000, 0.05, 0.0020, 25), kind="money", what="value_new")
    expect.close(gap, grow(84_000, 0.05, 0.0020, 25) - grow(84_000, 0.05, 0.0075, 25), kind="money", what="gap")


@check("Equal charges leave no gap", category="edge", concept="fin.fees")
def equal(s):
    _, _, gap = s.call("charge_gap", 50_000, 0.04, 0.005, 0.005, 10)
    expect.close(gap, 0.0, kind="money", what="gap with equal charges")


@check("The gap widens with time", concept="fin.fees",
       feedback="Charges compound: forty years of the same gap is far more than twice twenty.")
def widens(s):
    _, _, short = s.call("charge_gap", 100_000, 0.06, 0.01, 0.001, 20)
    _, _, long = s.call("charge_gap", 100_000, 0.06, 0.01, 0.001, 40)
    expect.close(long, grow(100_000, 0.06, 0.001, 40) - grow(100_000, 0.06, 0.01, 40), kind="money", what="the forty-year gap")
    expect.true(long > 2 * short, "Forty years of the gap should be more than twice twenty years of it.")
