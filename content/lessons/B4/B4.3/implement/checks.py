import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

RECORD = pd.read_csv("thursley_record.csv")
FUND, BENCH = RECORD["fund_return"], RECORD["benchmark_return"]
SAMPLE = [0.012, -0.004, 0.021, 0.003, -0.015, 0.009, 0.017, -0.002]


def reference(x, level):
    """scipy's own interval, an independent route to the same numbers."""
    x = np.asarray(x, dtype=float)
    return stats.t.interval(level, len(x) - 1, loc=x.mean(), scale=stats.sem(x))


def interval(s, name, *args, label, **kwargs):
    got = s.call(name, *args, **kwargs)
    expect.true(isinstance(got, (tuple, list)) and len(got) == 2,
                f"`{label}` should return a tuple (low, high), but it returned {short(got)}.")
    return got


def compare(s, x, level, label):
    got = interval(s, "mean_interval", x, level, label=label)
    low, high = reference(x, level)
    expect.close(got[0], low, kind="closed_form", what=f"{label}[0]")
    expect.close(got[1], high, kind="closed_form", what=f"{label}[1]")


@check("The 95% interval for a mean, against scipy", concept="stat.confidence_intervals",
       feedback="The interval is the mean plus and minus the t multiplier times the standard error, with the standard "
       "error the sample standard deviation (ddof=1) over the square root of n.")
def ninety_five(s):
    compare(s, SAMPLE, 0.95, "mean_interval(sample, 0.95)")


@check("Other confidence levels", concept="stat.confidence_intervals",
       feedback="For a two-sided interval at level L, the multiplier is the t quantile at 1 - (1 - L) / 2: 0.95 for a "
       "90% interval, 0.995 for a 99% one. Using `level` itself as the quantile gives a one-sided multiplier.")
def levels(s):
    compare(s, SAMPLE, 0.90, "mean_interval(sample, 0.90)")
    compare(s, SAMPLE, 0.99, "mean_interval(sample, 0.99)")


@check("Small samples use the t distribution", category="numerical", concept="stat.t_distribution",
       feedback="With n observations the multiplier comes from the t distribution with n - 1 degrees of freedom, not "
       "from the normal: for three observations it is 4.30, not 1.96.")
def small(s):
    compare(s, [0.01, -0.02, 0.025], 0.95, "mean_interval([0.01, -0.02, 0.025], 0.95)")


@check("Two observations: one degree of freedom", category="edge", concept="stat.t_distribution",
       feedback="Two observations leave one degree of freedom, and a 95% multiplier of 12.7. The interval is very wide, "
       "which is the right answer.")
def two(s):
    compare(s, [0.03, -0.01], 0.95, "mean_interval([0.03, -0.01], 0.95)")


@check("The interval is centred on the sample mean, and the default level is 95%", concept="stat.confidence_intervals",
       feedback="A t-interval is symmetric: its midpoint is the sample mean. Give `level` a default of 0.95.")
def centred(s):
    got = interval(s, "mean_interval", SAMPLE, label="mean_interval(sample)")
    expect.close((got[0] + got[1]) / 2, float(np.mean(SAMPLE)), kind="closed_form", what="the midpoint of mean_interval(sample)")
    explicit = interval(s, "mean_interval", SAMPLE, 0.95, label="mean_interval(sample, 0.95)")
    expect.close(got[0], explicit[0], kind="closed_form", what="mean_interval(sample)[0], the default level, against 0.95")


@check("Thursley's annualised interval", concept="stat.confidence_intervals",
       feedback="Subtract the benchmark's return from the fund's each month, build the interval for the monthly mean, "
       "and multiply both ends by 12: an arithmetic mean annualises by multiplication.")
def thursley(s):
    got = interval(s, "active_interval", FUND, BENCH, 12, label="active_interval(fund, benchmark, 12)")
    low, high = reference(FUND.to_numpy() - BENCH.to_numpy(), 0.95)
    expect.close(got[0], 12 * low, kind="closed_form", what="active_interval(fund, benchmark, 12)[0]")
    expect.close(got[1], 12 * high, kind="closed_form", what="active_interval(fund, benchmark, 12)[1]")


@check("Daily data, a different level, and lists", category="edge", concept="stat.annualisation",
       feedback="`periods_per_year` scales both ends; `level` must be passed on to the interval; and the returns may "
       "arrive as plain lists, so convert them to arrays before subtracting.")
def daily(s):
    rng = np.random.default_rng(20261201)
    fund = (rng.normal(0.0004, 0.011, 300)).round(5).tolist()
    bench = (rng.normal(0.0003, 0.010, 300)).round(5).tolist()
    got = interval(s, "active_interval", fund, bench, 252, 0.90, label="active_interval(fund, bench, 252, 0.90)")
    low, high = reference(np.array(fund) - np.array(bench), 0.90)
    expect.close(got[0], 252 * low, kind="closed_form", what="active_interval(fund, bench, 252, 0.90)[0]")
    expect.close(got[1], 252 * high, kind="closed_form", what="active_interval(fund, bench, 252, 0.90)[1]")


@check("A Series is accepted and nothing passed in is changed", category="quality", concept="stat.confidence_intervals",
       feedback="Work on arrays made from the inputs; do not subtract into the Series you were given or sort it in place.")
def no_mutation(s):
    from_series = interval(s, "mean_interval", pd.Series(SAMPLE), 0.95, label="mean_interval(pd.Series(sample), 0.95)")
    from_array = interval(s, "mean_interval", np.array(SAMPLE), 0.95, label="mean_interval(np.array(sample), 0.95)")
    expect.close(from_series[0], from_array[0], kind="closed_form", what="mean_interval of a Series against an array")
    s.expect_no_mutation("mean_interval", pd.Series(SAMPLE), 0.95)
    s.expect_no_mutation("active_interval", FUND.copy(), BENCH.copy(), 12)
