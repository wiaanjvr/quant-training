import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

TIMING = (
    "Each flow grows only for the part of the period after it arrived: its exponent is the calendar days "
    "left after it divided by the days in the whole period. The first call grows for all of it."
)


def series(dates, amounts):
    return pd.Series(amounts, index=pd.to_datetime(dates))


def reference(flows, end_date, end_value):
    """The rate by bisection, so that the answer does not depend on any particular solver."""
    days = np.array([(day - flows.index[0]).days for day in flows.index], dtype=float)
    period = (pd.Timestamp(end_date) - flows.index[0]).days

    def gap(rate):
        return sum(f * (1 + rate) ** ((period - d) / period) for f, d in zip(flows, days)) - end_value

    low, high = -0.99, 10.0
    for _ in range(200):
        middle = (low + high) / 2
        if (gap(low) < 0) == (gap(middle) < 0):
            low = middle
        else:
            high = middle
    return (low + high) / 2


def answer(s, flows, end_date, end_value, what):
    result = s.call("commitment_return", flows, pd.Timestamp(end_date), end_value)
    if isinstance(result, (pd.Series, np.ndarray, list, tuple)):
        raise CheckFailed(f"`{what}` should return one number, but it returned {short(result)}.")
    expect.is_type(result, float, what=what)
    return result


@check("A single call: 1,000,000 worth 1,080,000 at the end is 0.08", concept="fin.money_weighted_return",
       feedback="With one flow there is nothing to weight: the answer is the end value over the call, less one, for the period.")
def single_call(s):
    got = answer(s, series(["2026-01-15"], [1_000_000.0]), "2026-07-15", 1_080_000.0, "commitment_return(flows, end_date, 1080000.0)")
    expect.close(got, 0.08, tol=1e-7, what="commitment_return(...) for a single call")


@check("A second call half way through grows for half the period", concept="fin.money_weighted_return", feedback=TIMING)
def second_call(s):
    flows = series(["2026-01-01", "2026-01-02"], [100.0, 100.0])
    got = answer(s, flows, "2026-01-03", 231.0, "commitment_return(flows, end_date, 231.0)")
    expect.close(got, 0.21, tol=1e-7, what="commitment_return(...) for 100, then 100 more half way, worth 231")


@check(
    "A distribution is money taken out",
    category="edge",
    concept="fin.money_weighted_return",
    feedback="A distribution is negative: the trust has that money back, so it is no longer earning inside the "
    "fund. Grow it for the rest of the period like any other flow, with its sign.",
)
def distribution(s):
    flows = series(["2026-01-01", "2026-01-02"], [300.0, -110.0])
    got = answer(s, flows, "2026-01-03", 242.0, "commitment_return(flows, end_date, 242.0)")
    expect.close(got, 0.21, tol=1e-7, what="commitment_return(...) for 300, then 110 back half way, worth 242")


@check("The trust's own calls and distribution", category="numerical", concept="ds.scipy_optimize",
       feedback="Solve for the rate numerically, on a bracket that contains it, and return the period figure, not an annual one. " + TIMING)
def trust_case(s):
    flows = series(["2025-03-03", "2025-09-01", "2026-02-02", "2026-06-15"], [2_000_000.0, 1_500_000.0, 1_000_000.0, -600_000.0])
    got = answer(s, flows, "2026-10-30", 4_450_000.0, "commitment_return(flows, end_date, 4450000.0)")
    expect.close(got, reference(flows, "2026-10-30", 4_450_000.0), tol=1e-7, what="commitment_return(...) for the trust's flows")


@check("A loss, and a call on the statement date", category="edge", concept="fin.money_weighted_return",
       feedback="A call on the last day has no time left to grow: it counts at face value. A rate below zero is a loss, and the solver's bracket must reach it.")
def loss_and_last_day(s):
    flows = series(["2026-02-02", "2026-05-04", "2026-09-30"], [500_000.0, 250_000.0, 100_000.0])
    got = answer(s, flows, "2026-09-30", 790_000.0, "commitment_return(flows, end_date, 790000.0)")
    expect.close(got, reference(flows, "2026-09-30", 790_000.0), tol=1e-7, what="commitment_return(...) for a period that lost money")
    expect.true(got < 0, "This period lost money: the return should be negative.")


@check("flows is left as it was", category="quality", concept="fin.money_weighted_return",
       feedback="Compute from the Series without changing it: no sorting or re-indexing in place.")
def untouched(s):
    flows = series(["2026-01-01", "2026-04-01"], [100.0, 50.0])
    before = flows.copy()
    s.fn("commitment_return")(flows, pd.Timestamp("2026-12-31"), 160.0)
    expect.true(flows.equals(before), "`commitment_return` changed the flows it was given.")
