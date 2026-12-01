import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

FUND = pd.read_csv("fundamentals.csv")
PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
_DPS = {(r.ticker, r.fiscal_year): r.dividend_per_share for r in FUND.itertuples()}
_CLOSE = {(r.date, r.ticker): r.close for r in PRICES.itertuples()}
_DATES = sorted(PRICES["date"].unique())


def reference(fiscal_year):
    """The cohort from dictionaries and a sorted list of dates, without pivot."""
    start = next(d for d in _DATES if d >= pd.Timestamp(f"{fiscal_year + 1}-03-01"))
    end = [d for d in _DATES if d < pd.Timestamp(f"{fiscal_year + 2}-03-01")][-1]
    rows = {}
    for ticker in sorted(FUND["ticker"].unique()):
        before = _DPS[(ticker, fiscal_year - 1)]
        if before > 0:
            rows[ticker] = (_DPS[(ticker, fiscal_year)] > before, _CLOSE[(end, ticker)] / _CLOSE[(start, ticker)] - 1)
    return rows, start, end


def welch(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    a, b = x.var(ddof=1) / len(x), y.var(ddof=1) / len(y)
    t = (x.mean() - y.mean()) / math.sqrt(a + b)
    df = (a + b) ** 2 / (a**2 / (len(x) - 1) + b**2 / (len(y) - 1))
    from scipy import stats
    return x.mean() - y.mean(), t, df, 2 * stats.t.sf(abs(t), df)


def cohort(s, year):
    got = s.call("dividend_cohort", FUND, PRICES, year)
    label = f"dividend_cohort(fundamentals, prices, {year})"
    expect.true(isinstance(got, pd.DataFrame), f"`{label}` should return a DataFrame, but it returned {short(got)}.")
    expect.true(list(got.columns) == ["raised", "next_year_return"],
                f"`{label}` should have the columns ['raised', 'next_year_return'], but it has {list(got.columns)}.")
    return got, label


def cohort_ok(s, year):
    got, label = cohort(s, year)
    ref, _, _ = reference(year)
    expect.true(list(got.index) == list(ref),
                f"`{label}` should hold the {len(ref)} companies that paid a dividend for FY{year - 1}, in alphabetical "
                f"order; it holds {len(got)}, starting {list(got.index)[:3]}.")
    raised = [bool(v) for v in got["raised"]]
    expect.true(raised == [ref[t][0] for t in ref], f"`{label}['raised']` differs from the dividends: "
                f"{sum(raised)} raisers where there are {sum(ref[t][0] for t in ref)}.")
    expect.seq_close(got["next_year_return"].to_numpy(), [ref[t][1] for t in ref], tol=1e-12, what=f"{label}['next_year_return']")


@check("The FY2023 cohort: payers, raisers and their next-year returns", concept="stat.null_alternative",
       feedback="Keep the companies with a dividend above zero for FY2022. A raiser's FY2023 dividend is above its FY2022 "
       "one. Returns run from the first trading day on or after 1 March 2024 to the last before 1 March 2025.")
def fy2023(s):
    cohort_ok(s, 2023)


@check("The FY2024 cohort starts on the first trading day of March", category="edge", concept="stat.null_alternative",
       feedback="1 March 2025 was a Saturday, so the holding starts on Monday 3 March. Find the first date in the price "
       "table on or after 1 March, and the last date before 1 March of the following year.")
def fy2024(s):
    cohort_ok(s, 2024)


@check("Companies that paid nothing the year before are left out", category="edge", concept="stat.null_alternative",
       feedback="A company with no dividend to raise or cut is not part of Tobias's comparison; Aldermoor Systems "
       "(ALD), for instance, paid nothing.")
def non_payers(s):
    got, label = cohort(s, 2023)
    expect.true("ALD" not in got.index, f"`{label}` includes ALD, which paid no dividend for FY2022.")


@check("raiser_test on FY2023", concept="stat.t_tests",
       feedback="Split the cohort by `raised`, take raisers minus others, and apply Welch's test: each group's own "
       "variance, the Welch-Satterthwaite degrees of freedom, and a two-sided p-value.")
def test_2023(s):
    ref, _, _ = reference(2023)
    r = [ref[t][1] for t in ref if ref[t][0]]
    o = [ref[t][1] for t in ref if not ref[t][0]]
    frame = pd.DataFrame({"raised": [ref[t][0] for t in ref], "next_year_return": [ref[t][1] for t in ref]}, index=list(ref))
    got = s.call("raiser_test", frame)
    expect.true(isinstance(got, dict), f"`raiser_test(cohort)` should return a dict, but it returned {short(got)}.")
    expect.equal(got.get("n_raisers"), len(r), what='raiser_test(cohort)["n_raisers"]')
    expect.equal(got.get("n_others"), len(o), what='raiser_test(cohort)["n_others"]')
    difference, t, df, p = welch(r, o)
    for key, value in (("difference", difference), ("t", t), ("df", df), ("p_value", p)):
        expect.close(got.get(key), value, kind="closed_form", what=f'raiser_test(cohort)["{key}"]')


@check("raiser_test on FY2024: unequal groups", concept="stat.t_tests",
       feedback="With 40 raisers and 14 others of different spreads, Welch's degrees of freedom fall well below 52. The "
       "difference keeps its sign: raisers minus others.")
def test_2024(s):
    ref, _, _ = reference(2024)
    frame = pd.DataFrame({"raised": [ref[t][0] for t in ref], "next_year_return": [ref[t][1] for t in ref]}, index=list(ref))
    got = s.call("raiser_test", frame)
    difference, t, df, p = welch([ref[k][1] for k in ref if ref[k][0]], [ref[k][1] for k in ref if not ref[k][0]])
    for key, value in (("difference", difference), ("df", df), ("p_value", p)):
        expect.close(got.get(key), value, kind="closed_form", what=f'raiser_test(fy2024 cohort)["{key}"]')


@check("raiser_test on a cohort of six, by hand", concept="stat.type_errors",
       feedback="The difference is the raisers' mean minus the others' mean. With two raisers and four others the "
       "degrees of freedom are small and the p-value large.")
def by_hand(s):
    frame = pd.DataFrame({"raised": [True, False, True, False, False, False],
                          "next_year_return": [0.15, 0.02, 0.09, -0.04, 0.05, 0.01]}, index=list("ABCDEF"))
    got = s.call("raiser_test", frame)
    difference, t, df, p = welch([0.15, 0.09], [0.02, -0.04, 0.05, 0.01])
    expect.close(got.get("difference"), difference, kind="closed_form", what='raiser_test(six)["difference"]')
    expect.close(got.get("p_value"), p, kind="closed_form", what='raiser_test(six)["p_value"]')


@check("The tables passed in are not changed", category="quality", concept="stat.t_tests",
       feedback="Pivot and filter into new objects; never add a column to `fundamentals` or `prices`.")
def no_mutation(s):
    s.expect_no_mutation("dividend_cohort", FUND.copy(), PRICES.copy(), 2023)
