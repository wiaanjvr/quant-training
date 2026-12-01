import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

COHORTS = pd.read_csv("dividend_cohorts.csv")
_navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
KEYS = {"mean_gap", "p_mean", "median_gap", "p_median", "top_company", "gap_without_top", "p_without_top"}
N_PERM = 20_000
# Shares of 1,000,000 shuffles or sign patterns (the author's reference; standard error at most 0.0005).
TRUTH = {2023: {"p_mean": 0.47794, "p_median": 0.56932, "p_without_top": 0.82160, "top": "ARDM"},
         2024: {"p_mean": 0.29258, "p_median": 0.04679, "p_without_top": 0.10897, "top": "MMU"},
         "HAEF": 0.80148, "MWEF": 0.00785}


def se(p):
    return math.sqrt(p * (1 - p) / N_PERM + 0.0005**2)


def cohort(s, year, seed):
    got = s.call("cohort_tests", COHORTS, year, N_PERM, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, dict) and set(got) == KEYS,
                f"`cohort_tests(cohorts, {year}, 20000, rng)` should return a dict with the keys {sorted(KEYS)}, but it returned {short(got)}.")
    return got


def gaps(year, drop=None):
    c = COHORTS[COHORTS["fiscal_year"] == year]
    if drop:
        c = c[c["ticker"] != drop]
    r, o = c.loc[c["raised"], "next_year_return"], c.loc[~c["raised"], "next_year_return"]
    return r.mean() - o.mean(), r.median() - o.median()


def check_year(s, year, seed):
    got = cohort(s, year, seed)
    mean_gap, median_gap = gaps(year)
    expect.close(got["mean_gap"], mean_gap, kind="closed_form", what=f'cohort_tests(cohorts, {year}, ...)["mean_gap"]')
    expect.close(got["median_gap"], median_gap, kind="closed_form", what=f'cohort_tests(cohorts, {year}, ...)["median_gap"]')
    for key in ("p_mean", "p_median"):
        expect.estimate(got[key], TRUTH[year][key], se(TRUTH[year][key]), what=f'cohort_tests(cohorts, {year}, ...)["{key}"]')
    return got


@check("FY2023: means and medians", concept="stat.permutation_tests",
       feedback="Raisers minus others, with the labels shuffled 20,000 times: about 0.48 for the means and 0.57 for the "
       "medians. Pass the statistic each test needs; the shuffling is the same.")
def fy2023(s):
    check_year(s, 2023, 20261331)


@check("FY2024: means and medians", concept="stat.permutation_tests",
       feedback="The same tests on the FY2024 cohort: about 0.29 for the means and 0.047 for the medians.")
def fy2024(s):
    check_year(s, 2024, 20261332)


@check("Without the top company", category="edge", concept="stat.assumption_checks",
       feedback="Leave out the one company with the cohort's largest next-year return (Arden Motors in FY2023, Marlow "
       "Mutual in FY2024), whichever group it is in, and rerun the test of means.")
def without_top(s):
    for year, seed in ((2023, 20261333), (2024, 20261334)):
        got = cohort(s, year, seed)
        expect.equal(got["top_company"], TRUTH[year]["top"], what=f'cohort_tests(cohorts, {year}, ...)["top_company"]')
        expect.close(got["gap_without_top"], gaps(year, TRUTH[year]["top"])[0], kind="closed_form", what=f'cohort_tests(cohorts, {year}, ...)["gap_without_top"]')
        expect.estimate(got["p_without_top"], TRUTH[year]["p_without_top"], se(TRUTH[year]["p_without_top"]), what=f'cohort_tests(cohorts, {year}, ...)["p_without_top"]')


def manager(s, fund, bench, seed, label):
    got = s.call("manager_sign_test", fund, bench, N_PERM, rng=np.random.default_rng(seed))
    ok = isinstance(got, tuple) and len(got) == 2
    expect.true(ok, f"`manager_sign_test({label})` should return (annual_mean, p), but it returned {short(got)}.")
    return got


def active(fund, bench):
    return (fund.resample("ME").last().pct_change() - bench.resample("ME").last().pct_change()).dropna()


@check("Halberd's sign-flip test", concept="stat.exchangeability",
       feedback="Month-end levels of both, monthly returns with the first month dropped, fund minus benchmark; then flip "
       "the signs of those 35 differences at random. The mean is about -0.0066 a year and p about 0.80.")
def halberd(s):
    got = manager(s, _navs["HAEF"], INDEX, 20261335, "halberd, index, 20000, rng")
    expect.close(got[0], 12 * active(_navs["HAEF"], INDEX).mean(), kind="closed_form", what="manager_sign_test(halberd, ...)[0]")
    expect.estimate(got[1], TRUTH["HAEF"], se(TRUTH["HAEF"]), what="manager_sign_test(halberd, ...)[1]")


@check("The index fund: a small, consistent shortfall", category="edge", concept="stat.exchangeability",
       feedback="MWEF trails the index by its fee almost every month, so few sign patterns produce a mean as far from zero: "
       "p about 0.008.")
def index_fund(s):
    got = manager(s, _navs["MWEF"], INDEX, 20261336, "mwef, index, 20000, rng")
    expect.estimate(got[1], TRUTH["MWEF"], se(TRUTH["MWEF"]), what="manager_sign_test(mwef, ...)[1]")


@check("Only the months both series have", category="edge", concept="stat.exchangeability",
       feedback="A fund whose record starts later than its benchmark's is compared only in the months both have, matched "
       "by month, after the first month of each is dropped.")
def months(s):
    fund = _navs["HAEF"].loc["2024-06-01":]
    got = manager(s, fund, INDEX, 20261337, "halberd from June 2024, index, 20000, rng")
    expect.close(got[0], 12 * active(fund, INDEX).mean(), kind="closed_form", what="manager_sign_test(halberd from June 2024, ...)[0]")


@check("Reproducible, and nothing changed", category="quality", concept="stat.permutation_tests",
       feedback="Draw only from `rng`, and never sort, filter or add columns to the caller's table in place.")
def quality(s):
    a = cohort(s, 2023, 5)
    b = cohort(s, 2023, 5)
    expect.true(a == b, "`cohort_tests` gave different results for the same seed.")
    expect.true(not s.uses_global_random(), "Your code draws from global random state somewhere instead of from `rng`.")
    copy = COHORTS.copy()
    s.fn("cohort_tests")(copy, 2024, 100, np.random.default_rng(6))
    expect.true(copy.equals(COHORTS), "`cohort_tests` changed the table it was given.")
