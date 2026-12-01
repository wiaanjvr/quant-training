import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

MODELS = pd.read_csv("model_portfolios.csv", index_col="date", parse_dates=True)
COLUMNS = ["since_launch", "annual_return", "annual_volatility", "bad_day", "tail_ratio", "max_drawdown"]
ANNUAL = ["annual_return", "annual_volatility"]


def reference(column):
    """The six figures from a plain array of one portfolio's values (NaN before launch), without pandas."""
    v = np.asarray(column, dtype=float)
    v = v[~np.isnan(v)]
    r = v[1:] / v[:-1] - 1
    n = len(r)
    total = v[-1] / v[0] - 1
    sd = math.sqrt(((r - r.mean()) ** 2).sum() / (n - 1))
    srt = np.sort(r)
    h = (n - 1) * 0.05
    lo = math.floor(h)
    med = np.median(r)
    figures = {
        "since_launch": total,
        "annual_return": (1 + total) ** (252 / n) - 1 if n >= 252 else math.nan,
        "annual_volatility": sd * math.sqrt(252) if n >= 252 else math.nan,
        "bad_day": srt[lo] + (h - lo) * (srt[lo + 1] - srt[lo]),
        "tail_ratio": sd / (1.4826 * np.median(np.abs(r - med))),
        "max_drawdown": float((1 - v / np.maximum.accumulate(v)).max()),
    }
    return figures, r


def sheet(s, values, label):
    got = s.call("fact_sheet", values)
    expect.true(isinstance(got, pd.DataFrame), f"`fact_sheet({label})` should return a DataFrame, but it returned {short(got)}.")
    expect.true(list(got.index) == list(values.columns),
                f"`fact_sheet({label})` should have one row per portfolio, indexed {list(values.columns)} in that order, "
                f"but its index is {list(got.index)}.")
    expect.true(list(got.columns) == COLUMNS,
                f"`fact_sheet({label})` should have the columns {COLUMNS}, in that order, but it has {list(got.columns)}.")
    return got


def compare(s, values, label, names, columns):
    got = sheet(s, values, label)
    for name in names:
        ref, _ = reference(values[name])
        for column in columns:
            value, expected = got.loc[name, column], ref[column]
            what = f'fact_sheet({label}).loc["{name}", "{column}"]'
            if math.isnan(expected):
                expect.true(value is not None and isinstance(value, (float, np.floating)) and math.isnan(value),
                            f"`{what}` should be NaN, because that record has fewer than 252 daily returns, but it is {short(value)}.")
            elif column == "tail_ratio":
                # 1.4826 or scipy's exact normal constant 1.482602...: both are the firm's definition
                expect.close(value, expected, rel=1e-5, tol=0, what=what)
            else:
                expect.close(value, expected, kind="closed_form", what=what)


@check("One row per portfolio, in the columns' order, with the six columns", category="quality",
       concept="stat.location_spread",
       feedback="Index the result by the column names of `values`, in their order, and give it exactly the six columns of "
       "Eleanor's table, in her order.")
def layout(s):
    sheet(s, MODELS, "models")


@check("Cautious, Balanced and Growth: return since launch, compound annual return and volatility",
       concept="stat.annualisation",
       feedback="The annual return compounds the total over n / 252 firm years, n being the number of daily returns; "
       "the volatility is the daily sample standard deviation times sqrt(252).")
def annual(s):
    compare(s, MODELS, "models", ["cautious", "balanced", "growth"], ["since_launch"] + ANNUAL)


@check("The bad day, the tail ratio and the maximum drawdown", concept="stat.quantiles",
       feedback="The bad day is the 0.05 quantile of the daily returns with linear interpolation. The tail ratio divides "
       "the sample standard deviation by 1.4826 times the median of |r - median(r)|. The drawdown is the largest "
       "1 - value / running peak.")
def tails(s):
    compare(s, MODELS, "models", ["cautious", "balanced", "growth"], ["bad_day", "tail_ratio", "max_drawdown"])


@check("Income: measured from its own launch, and not annualised", category="edge", concept="stat.annualisation",
       feedback="A portfolio that launched later has empty values before its launch; its record, its returns and its "
       "drawdown start at its first value. With fewer than 252 daily returns its two annual figures are NaN, and the "
       "other four are still reported.")
def income(s):
    compare(s, MODELS, "models", ["income"], COLUMNS)


@check("FINDINGS reproduce the table and the record", concept="stat.annualisation",
       feedback="`\"highest_annual_return\"` names the row with the largest `annual_return`; `\"growth_drag\"` is Growth's "
       "mean daily return times 252 minus its compound annual return; Income may not show an annualised figure.")
def findings(s):
    found = s.findings({"highest_annual_return": tuple(MODELS.columns), "growth_drag": "number",
                        "annualise_income": "bool", "caveat": "text"})
    ref, r = reference(MODELS["growth"])
    expect.true(found["highest_annual_return"] == "cautious",
                "`FINDINGS[\"highest_annual_return\"]` should name the portfolio with the largest compound annual return "
                "in your table.")
    expect.close(found["growth_drag"], r.mean() * 252 - ref["annual_return"], tol=5e-6, what='FINDINGS["growth_drag"]')
    expect.true(found["annualise_income"] is False or found["annualise_income"] == np.False_,
                "`FINDINGS[\"annualise_income\"]`: Income has fewer than 252 daily returns, and the firm does not "
                "annualise a record shorter than a year.")


@check("Hidden check", hidden=True, category="edge", concept="stat.location_spread",
       feedback="A hidden case values the same portfolios in other units. Every figure on the panel is built from "
       "returns or ratios of values, so multiplying a portfolio's values by a constant must leave its row unchanged.")
def units(s):
    plain = sheet(s, MODELS, "models")
    scaled = sheet(s, MODELS * np.array([1000.0, 0.01, 7.5, 250.0]), "the portfolios in other units")
    a, b = plain.to_numpy(dtype=float), scaled.to_numpy(dtype=float)
    same = np.isclose(a, b, rtol=1e-9, atol=1e-12) | (np.isnan(a) & np.isnan(b))
    expect.true(same.all(), "Rescaling a portfolio's values changed at least one figure on its panel.")


@check("Hidden check", hidden=True, category="edge", concept="stat.annualisation",
       feedback="A hidden case has a record of exactly 252 daily returns, which is annualised (its annual return equals "
       "its return since launch), beside one of 251, which is not. Count returns, not values, and include the boundary.")
def boundary(s):
    v = MODELS["balanced"].to_numpy()
    dates = MODELS.index[:400]
    values = pd.DataFrame({"zeta": v[:400], "late": np.r_[[np.nan] * 147, v[200:453]],
                           "short": np.r_[[np.nan] * 148, v[300:552]]}, index=dates)
    compare(s, values, "a boundary case", ["zeta", "late", "short"], COLUMNS)
    got = s.call("fact_sheet", values)
    expect.close(got.loc["late", "annual_return"], got.loc["late", "since_launch"], kind="closed_form",
                 what="a 252-return record's annual return")


@check("Hidden check", hidden=True, category="quality", concept="stat.location_spread",
       feedback="The DataFrame passed in must come back exactly as it was. Work on each portfolio's own copy of its "
       "record; do not fill, drop or overwrite anything in `values` itself.")
def no_mutation(s):
    s.expect_no_mutation("fact_sheet", MODELS.copy())
