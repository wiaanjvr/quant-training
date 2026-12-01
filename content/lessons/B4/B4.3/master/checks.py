import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

RECORD = pd.read_csv("thursley_record.csv")
_prices = pd.read_csv("fund_prices.csv", parse_dates=["date"])
_haef = _prices[_prices["fund_id"] == "HAEF"].set_index("date")["nav"]
_index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
HAEF_DAILY = _haef.to_numpy()[1:] / _haef.to_numpy()[:-1] - 1
INDEX_DAILY = _index.to_numpy()[1:] / _index.to_numpy()[:-1] - 1
TRIALS = 4_000


def t_reference(active, periods, level=0.95):
    active = np.asarray(active, dtype=float)
    low, high = stats.t.interval(level, len(active) - 1, loc=active.mean(), scale=stats.sem(active))
    return periods * low, periods * high


def interval(s, fund, bench, periods, *rest, label):
    got = s.call("skill_interval", fund, bench, periods, *rest)
    expect.true(isinstance(got, (tuple, list)) and len(got) == 2 and all(np.isfinite(float(v)) for v in got),
                f"`skill_interval({label})` should return a tuple (low, high) of numbers, but it returned {short(got)}.")
    expect.true(float(got[0]) < float(got[1]), f"`skill_interval({label})` returned low {got[0]} above high {got[1]}.")
    return float(got[0]), float(got[1])


def close_to(got, ref, label):
    """Centre and width within a tolerance a correct method leaves; a normal multiplier on 36 months is 3.6% too narrow."""
    centre, width = (got[0] + got[1]) / 2, got[1] - got[0]
    expect.close(centre, (ref[0] + ref[1]) / 2, kind="closed_form", what=f"the centre of skill_interval({label})")
    expect.close(width, ref[1] - ref[0], rel=0.01, what=f"the width of skill_interval({label})")


def coverage(s, n, level, periods, seed, label):
    """Share of TRIALS simulated records, true annual mean 0.02, whose interval contains it."""
    rng = np.random.default_rng(seed)
    truth = 0.02
    bench = rng.normal(0.006, 0.04, (TRIALS, n))
    fund = bench + rng.normal(truth / periods, 0.05 / math.sqrt(periods), (TRIALS, n))
    fn = s.fn("skill_interval")
    hits = 0
    for k in range(TRIALS):
        try:
            low, high = fn(fund[k], bench[k], periods, level)
        except Exception as exc:  # noqa: BLE001
            expect.true(False, f"`skill_interval` raised {type(exc).__name__} on a simulated record of {n} periods: {exc}")
        hits += low <= truth <= high
    expect.estimate(hits / TRIALS, level, math.sqrt(level * (1 - level) / TRIALS), what=f"coverage of {label}")


@check("Thursley's 95% interval", concept="stat.confidence_intervals",
       feedback="Active return each month is the fund's minus the benchmark's. The interval for their mean uses the "
       "standard error and a multiplier that allows for estimating the standard deviation from 36 months; annualise "
       "both ends with 12.")
def thursley(s):
    got = interval(s, RECORD["fund_return"], RECORD["benchmark_return"], 12, label="thursley, 12")
    close_to(got, t_reference(RECORD["fund_return"] - RECORD["benchmark_return"], 12), "thursley, 12")


@check("Halberd's daily record", concept="stat.confidence_intervals",
       feedback="With 252 periods a year the interval for the annualised mean is the period interval times 252.")
def halberd(s):
    got = interval(s, HAEF_DAILY, INDEX_DAILY, 252, label="haef daily, index daily, 252")
    close_to(got, t_reference(HAEF_DAILY - INDEX_DAILY, 252), "haef daily, index daily, 252")


@check("A record of two periods still gives an interval", category="edge", concept="stat.t_distribution",
       feedback="Two observations leave one degree of freedom: the interval exists, and is very wide. Nothing in the "
       "function should need more than two periods.")
def two_periods(s):
    fund, bench = [0.021, -0.004], [0.010, 0.002]
    got = interval(s, fund, bench, 12, label="[0.021, -0.004], [0.010, 0.002], 12")
    close_to(got, t_reference(np.array(fund) - np.array(bench), 12), "[0.021, -0.004], [0.010, 0.002], 12")


@check("FINDINGS: both managers, and whether either shows skill", concept="stat.ci_interpretation",
       feedback="Report Thursley's interval from its monthly record and Halberd's from daily or monthly data. An "
       "interval that contains zero shows no evidence of skill.")
def findings(s):
    found = s.findings({"thursley_low": "number", "thursley_high": "number", "haef_low": "number", "haef_high": "number",
                        "skill_shown": "bool", "limitations": "text"})
    ref = t_reference(RECORD["fund_return"] - RECORD["benchmark_return"], 12)
    expect.close(found["thursley_low"], ref[0], tol=0.002, what='FINDINGS["thursley_low"]')
    expect.close(found["thursley_high"], ref[1], tol=0.002, what='FINDINGS["thursley_high"]')
    # Any honest frequency is accepted: daily (-0.053, 0.041), weekly (-0.055, 0.042), month-end (-0.060, 0.047) and
    # months compounded from daily returns (-0.057, 0.047) all have centres near -0.006 and widths of 0.09 to 0.11.
    centre, width = (found["haef_low"] + found["haef_high"]) / 2, found["haef_high"] - found["haef_low"]
    expect.true(-0.0085 <= centre <= -0.0035 and 0.085 <= width <= 0.115,
                f"`FINDINGS[\"haef_low\"]` and `[\"haef_high\"]` ({found['haef_low']:.4f}, {found['haef_high']:.4f}) do not look like a "
                "95% interval for Halberd's annualised mean active return: from daily, weekly or monthly data, its centre is "
                "near -0.006 and its width about 0.09 to 0.11.")
    expect.true(not bool(found["skill_shown"]), "`FINDINGS[\"skill_shown\"]`: does either interval lie entirely above zero?")


@check("Hidden check", hidden=True, category="numerical", concept="stat.t_distribution",
       feedback="A hidden case simulates thousands of records of only eight periods with a known mean. Your intervals "
       "contained it less often than they claim: with so few observations the sample standard deviation is often too "
       "small, and the multiplier must allow for that.")
def short_records(s):
    coverage(s, 8, 0.95, 12, 20261231, "95% intervals from 8-period records")


@check("Hidden check", hidden=True, category="numerical", concept="stat.ci_interpretation",
       feedback="A hidden case checks coverage at levels other than 95%, on monthly and daily records. A two-sided "
       "interval at level L leaves (1 - L) / 2 in each tail.")
def other_levels(s):
    coverage(s, 24, 0.90, 12, 20261232, "90% intervals from 24-month records")
    coverage(s, 60, 0.99, 252, 20261233, "99% intervals from 60-day records")


@check("Hidden check", hidden=True, category="edge", concept="stat.annualisation",
       feedback="A hidden case passes lists, uses the default level, and compares the same record annualised with 12 and "
       "with 252: an arithmetic mean's interval scales in proportion to the periods a year. The inputs must be left as "
       "they were.")
def scaling(s):
    fund, bench = RECORD["fund_return"].tolist(), RECORD["benchmark_return"].tolist()
    monthly = interval(s, fund, bench, 12, label="lists, 12")
    daily = interval(s, fund, bench, 252, label="lists, 252")
    expect.close(daily[0] * 12 / 252, monthly[0], kind="closed_form", what="the low end rescaled from 252 to 12")
    expect.close(daily[1] * 12 / 252, monthly[1], kind="closed_form", what="the high end rescaled from 252 to 12")
    explicit = interval(s, fund, bench, 12, 0.95, label="lists, 12, 0.95")
    expect.close(explicit[0], monthly[0], kind="closed_form", what="the default level against 0.95")
    s.expect_no_mutation("skill_interval", RECORD["fund_return"].copy(), RECORD["benchmark_return"].copy(), 12)
