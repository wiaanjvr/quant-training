import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

GROWTH = pd.read_csv("model_portfolios.csv", index_col="date", parse_dates=True)["growth"]
ROWS = ["henrik", "lerato", "sophie", "firm"]
COLUMNS = ["average_return", "risk"]


def sample_sd(x):
    x = np.asarray(x, dtype=float)
    return math.sqrt(((x - x.mean()) ** 2).sum() / (len(x) - 1))


def reference(values):
    """The four rows from plain arrays; month ends found by grouping on (year, month), not by resample."""
    v = values.to_numpy(dtype=float)
    daily = v[1:] / v[:-1] - 1
    n = len(daily)
    total = v[-1] / v[0] - 1
    month = values.index.year * 100 + values.index.month
    ends = np.array([v[month == m][-1] for m in sorted(set(month))])
    monthly = ends[1:] / ends[:-1] - 1
    vol = sample_sd(daily) * math.sqrt(252)
    peak = np.maximum.accumulate(v)
    return {
        "henrik": (daily.mean() * 252, vol),
        "lerato": (monthly.mean() * 12, sample_sd(monthly) * math.sqrt(12)),
        "sophie": (total / (n / 252), float((1 - v / peak).max())),
        "firm": ((1 + total) ** (252 / n) - 1, vol),
    }


def table(s, values, label):
    got = s.call("adviser_figures", values)
    expect.true(isinstance(got, pd.DataFrame), f"`adviser_figures({label})` should return a DataFrame, but it returned {short(got)}.")
    expect.true(list(got.index) == ROWS, f"`adviser_figures({label})` should have the index {ROWS}, in that order, but it has {list(got.index)}.")
    expect.true(list(got.columns) == COLUMNS, f"`adviser_figures({label})` should have the columns {COLUMNS}, in that order, but it has {list(got.columns)}.")
    return got


def row(s, values, label, name):
    got, ref = table(s, values, label), reference(values)
    for column, expected in zip(COLUMNS, ref[name]):
        expect.close(got.loc[name, column], expected, kind="closed_form", what=f'adviser_figures({label}).loc["{name}", "{column}"]')


@check("The table has the four rows and two columns, in order", category="quality", concept="stat.location_spread",
       feedback="Index `[\"henrik\", \"lerato\", \"sophie\", \"firm\"]`, columns `[\"average_return\", \"risk\"]`. "
       "`pd.DataFrame.from_dict(rows, orient=\"index\", columns=[...])` keeps the rows in the order of the dict.")
def layout(s):
    table(s, GROWTH, "growth")


@check("Henrik: daily mean times 252, daily standard deviation times the square root of 252",
       concept="stat.annualisation",
       feedback="Henrik scales the daily figures: the mean by 252, the sample standard deviation (ddof=1) by sqrt(252).")
def henrik(s):
    row(s, GROWTH, "growth", "henrik")


@check("Lerato: month-end values, monthly returns, times 12 and the square root of 12", concept="stat.annualisation",
       feedback="Take the last value in each calendar month (`resample(\"ME\").last()`), compute returns between "
       "consecutive month ends, and drop the first month, which has nothing to compare with. Then the mean times 12 "
       "and the sample standard deviation times sqrt(12).")
def lerato(s):
    row(s, GROWTH, "growth", "lerato")


@check("Sophie: simple-interest average, and the worst peak-to-trough fall", concept="stat.location_spread",
       feedback="Sophie divides the total return by the number of years, n / 252 with n the number of daily returns. "
       "Her risk is the largest value of 1 - value / running peak, a positive decimal.")
def sophie(s):
    row(s, GROWTH, "growth", "sophie")


@check("The firm: compound annual return and annualised daily volatility", concept="stat.annualisation",
       feedback="Eleanor's definitions: (1 + total return) to the power 252 / n, less one; and the daily sample "
       "standard deviation times sqrt(252), the same volatility as Henrik's.")
def firm(s):
    row(s, GROWTH, "growth", "firm")


@check("robust_volatility: 1.4826 times the median absolute deviation, annualised", concept="stat.location_spread",
       feedback="The median absolute deviation is the median of |r - median(r)| over the daily returns. Multiply by "
       "1.4826 to put it on the scale of a standard deviation, and by sqrt(252) to annualise it.")
def robust(s):
    r = GROWTH.to_numpy()[1:] / GROWTH.to_numpy()[:-1] - 1
    expected = 1.4826 * np.median(np.abs(r - np.median(r))) * math.sqrt(252)
    expect.close(s.call("robust_volatility", GROWTH), expected, kind="closed_form", what="robust_volatility(growth)")


@check("A record that only rises has no drawdown, and its partial months still count", category="edge",
       concept="stat.annualisation",
       feedback="With no fall from any peak, Sophie's risk is exactly 0. Month ends are the last value in each calendar "
       "month in the record, including a final month that is not complete.")
def rising(s):
    dates = pd.bdate_range("2025-01-15", periods=70)
    values = pd.Series(250 * 1.001 ** np.arange(70) * (1 + 0.0005 * np.sin(np.arange(70)) ** 2), index=dates)
    values = values.cummax()
    got, ref = table(s, values, "a rising 70-day record"), reference(values)
    expect.close(got.loc["sophie", "risk"], 0.0, tol=1e-12, what='adviser_figures(rising).loc["sophie", "risk"]')
    for column, expected in zip(COLUMNS, ref["lerato"]):
        expect.close(got.loc["lerato", column], expected, kind="closed_form", what=f'adviser_figures(rising).loc["lerato", "{column}"]')


@check("A record that falls and never recovers", category="edge", concept="stat.location_spread",
       feedback="The worst fall can end on the last day: measure 1 - value / running peak at every date, the last one "
       "included. The simple-interest and compound averages are both negative when the record loses money.")
def falling(s):
    dates = pd.bdate_range("2024-03-01", periods=300)
    rng = np.random.default_rng(20261201)
    values = pd.Series(80 * np.cumprod(1 + rng.normal(-0.0015, 0.01, 300)), index=dates)
    got, ref = table(s, values, "a falling 300-day record"), reference(values)
    for name in ROWS:
        for column, expected in zip(COLUMNS, ref[name]):
            expect.close(got.loc[name, column], expected, kind="closed_form", what=f'adviser_figures(falling).loc["{name}", "{column}"]')


@check("The Series passed in is not changed", category="quality", concept="stat.location_spread",
       feedback="Compute returns and drawdowns into new objects; do not assign into `values` or call methods on it "
       "with `inplace=True`.")
def no_mutation(s):
    s.expect_no_mutation("adviser_figures", GROWTH.copy())
    s.expect_no_mutation("robust_volatility", GROWTH.copy())
