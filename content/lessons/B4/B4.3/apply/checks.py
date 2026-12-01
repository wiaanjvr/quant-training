import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

_prices = pd.read_csv("fund_prices.csv", parse_dates=["date"])
HAEF = _prices[_prices["fund_id"] == "HAEF"].set_index("date")["nav"]
MWEF = _prices[_prices["fund_id"] == "MWEF"].set_index("date")["nav"]
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]


def month_ends(values):
    """Last value of each calendar month, by grouping on (year, month) rather than by resample."""
    key = values.index.year * 100 + values.index.month
    return values.groupby(key).last().to_numpy(dtype=float)


def reference(fund, index, frequency, level):
    if frequency == "daily":
        f, i, periods = fund.to_numpy(float), index.to_numpy(float), 252
    else:
        f, i, periods = month_ends(fund), month_ends(index), 12
    active = (f[1:] / f[:-1] - 1) - (i[1:] / i[:-1] - 1)
    low, high = stats.t.interval(level, len(active) - 1, loc=active.mean(), scale=stats.sem(active))
    return periods * low, periods * high


def compare(s, fund, index, frequency, level, label):
    got = s.call("interval_from_values", fund, index, frequency, level)
    expect.true(isinstance(got, (tuple, list)) and len(got) == 2,
                f"`interval_from_values({label})` should return a tuple (low, high), but it returned {short(got)}.")
    low, high = reference(fund, index, frequency, level)
    expect.close(got[0], low, kind="closed_form", what=f"interval_from_values({label})[0]")
    expect.close(got[1], high, kind="closed_form", what=f"interval_from_values({label})[1]")


def years_by_search(mean, te, level=0.95, periods=12):
    if mean <= 0:
        return math.inf
    for years in range(1, 100_000):
        n = years * periods
        low, _ = stats.t.interval(level, n - 1, loc=mean / periods, scale=te / math.sqrt(periods) / math.sqrt(n))
        if low > 0:
            return years


@check("HAEF from daily values", concept="stat.confidence_intervals",
       feedback="Daily simple returns of both series, fund minus index each day, a t-interval for their mean, and both "
       "ends times 252.")
def haef_daily(s):
    compare(s, HAEF, INDEX, "daily", 0.95, "haef, index, \"daily\"")


@check("HAEF and MWEF from month-end values", concept="stat.confidence_intervals",
       feedback="Take the last value of each calendar month for both series (`resample(\"ME\").last()`), compute returns "
       "between consecutive month ends, drop the first month, and annualise with 12.")
def haef_monthly(s):
    compare(s, HAEF, INDEX, "monthly", 0.95, "haef, index, \"monthly\"")
    compare(s, MWEF, INDEX, "monthly", 0.95, "mwef, index, \"monthly\"")


@check("Another fund and another level", concept="stat.ci_interpretation",
       feedback="Pass `level` through to the t multiplier: a 90% interval uses the t quantile at 0.95.")
def other(s):
    compare(s, MWEF, INDEX, "daily", 0.90, "mwef, index, \"daily\", 0.90")
    compare(s, MWEF, INDEX, "daily", 0.99, "mwef, index, \"daily\", 0.99")


@check("Thursley's pitch needs 35 years", concept="stat.ci_interpretation",
       feedback="Convert the annual figures to monthly ones (the mean divided by 12, the tracking error by sqrt(12)), "
       "then find the first whole number of years whose 12 x years observations put the interval's lower end above "
       "zero. The multiplier changes with n too.")
def thirty_five(s):
    expect.equal(s.call("years_to_exclude_zero", 0.02, 0.06), years_by_search(0.02, 0.06), what="years_to_exclude_zero(0.02, 0.06)")


@check("Other edges, levels and frequencies", concept="stat.confidence_intervals",
       feedback="The answer grows with (tracking error / mean) squared, and a higher level needs more years. Use the "
       "`level` and `periods_per_year` you are given.")
def others(s):
    for args in [(0.03, 0.05), (0.05, 0.04), (0.02, 0.06, 0.90), (0.02, 0.06, 0.99), (0.02, 0.06, 0.95, 252)]:
        expect.equal(s.call("years_to_exclude_zero", *args), years_by_search(*args), what=f"years_to_exclude_zero{args}")


@check("No edge never clears zero", category="edge", concept="stat.ci_interpretation",
       feedback="With a mean of zero or below, the interval's lower end is below zero however long the record. Return "
       "`math.inf` rather than searching for ever.")
def never(s):
    for args in [(0.0, 0.05), (-0.006, 0.042)]:
        expect.true(s.call("years_to_exclude_zero", *args) == math.inf, f"`years_to_exclude_zero{args}` should be math.inf.")


@check("A short, precise record clears zero in its first year", category="edge", concept="stat.confidence_intervals",
       feedback="Start counting at one year, and test that year itself: a large edge with a small tracking error can "
       "clear zero immediately.")
def first_year(s):
    expect.equal(s.call("years_to_exclude_zero", 0.10, 0.02), years_by_search(0.10, 0.02), what="years_to_exclude_zero(0.10, 0.02)")


@check("The Series passed in are not changed", category="quality", concept="stat.confidence_intervals",
       feedback="Resample and compute returns into new objects; never assign back into `fund_values` or `index_values`.")
def no_mutation(s):
    s.expect_no_mutation("interval_from_values", HAEF.copy(), INDEX.copy(), "monthly")
