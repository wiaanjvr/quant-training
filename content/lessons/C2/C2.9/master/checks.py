import csv
import math
import statistics

import pandas as pd
from qcheck import CheckFailed, check, expect, short

COLUMNS = ["naive_forecast", "base_rate_forecast", "actual", "naive_error", "base_rate_error"]
FIELDS = {"naive_mae": "number", "base_rate_mae": "number", "share_within_5pct": "number", "abs_error_p90": "number",
          "better_method": ("naive", "base rate", "too close to call"), "advice": "text"}


# ---- an independent reference in plain Python --------------------------------------------------------


def reference(records):
    """records: iterable of (ticker, year, revenue). Returns {(ticker, origin): row}."""
    rev = {}
    for t, y, r in records:
        rev.setdefault(t, {})[int(y)] = float(r)
    years = sorted({y for v in rev.values() for y in v})
    out = {}
    for origin in years:
        growths = [v[origin] / v[origin - 1] - 1 for v in rev.values() if origin in v and origin - 1 in v]
        if not growths:
            continue
        median = statistics.median(growths)
        for t, v in rev.items():
            if origin - 1 in v and origin in v and origin + 1 in v:
                naive = v[origin] * v[origin] / v[origin - 1]
                base = v[origin] * (1 + median)
                actual = v[origin + 1]
                out[(t, origin)] = {"naive_forecast": naive, "base_rate_forecast": base, "actual": actual,
                                    "naive_error": naive / actual - 1, "base_rate_error": base / actual - 1}
    return dict(sorted(out.items()))


def file_records():
    with open("income_statement.csv", encoding="utf-8", newline="") as handle:
        return [(r["ticker"], r["fiscal_year"], r["revenue_m"]) for r in csv.DictReader(handle)]


def quantile(values, q):
    v = sorted(values)
    pos = (len(v) - 1) * q
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


def summary(expected):
    naive = [abs(r["naive_error"]) for r in expected.values()]
    base = [abs(r["base_rate_error"]) for r in expected.values()]
    return {"naive_mae": statistics.median(naive), "base_rate_mae": statistics.median(base),
            "share_within_5pct": sum(x <= 0.05 for x in naive) / len(naive), "abs_error_p90": quantile(naive, 0.9)}


def errors_of(s, frame, what):
    table = s.call("forecast_errors", frame)
    expect.true(isinstance(table, pd.DataFrame), f"`{what}` should return a DataFrame; it returned {short(table)}.")
    expect.true(list(table.index.names) == ["ticker", "origin"],
                f"`{what}` should be indexed by `ticker` and `origin`; its index names are {list(table.index.names)}.")
    expect.true(list(table.columns) == COLUMNS, f"`{what}` should have the columns {COLUMNS}; it has {list(table.columns)}.")
    return table


def compare(table, expected, what, columns=COLUMNS):
    got = [(str(t), int(o)) for t, o in table.index]
    expect.true(got == list(expected),
                f"`{what}` should have one row per company and origin year with enough history, sorted: {len(expected)} rows "
                f"starting {list(expected)[:2]}. It has {len(got)} rows starting {got[:2]}.")
    for key, row in expected.items():
        for c in columns:
            expect.close(float(table.loc[key, c]), row[c], tol=1e-12, rel=1e-9, what=f"{what}.loc[{key!r}, {c!r}]")


# ---- checks ------------------------------------------------------------------------------------------


@check("Naive forecasts and their errors for every company and origin year", concept="fin.forecast_humility",
       feedback="For each origin t with revenue in t - 1, t and t + 1, the naive forecast is revenue(t) times last year's "
       "growth factor, revenue(t) / revenue(t - 1), and its error is forecast / actual - 1.")
def naive(s):
    table = errors_of(s, pd.read_csv("income_statement.csv"), "forecast_errors(income)")
    compare(table, reference(file_records()), "errors", columns=["naive_forecast", "actual", "naive_error"])


@check("The base rate uses the median growth of the origin year", concept="fin.point_in_time_fundamentals",
       feedback="On 1 March of t + 1, the latest growth rates published are those of year t. Their median across every "
       "company is the base rate. The growth of year t + 1 is what is being forecast, so it cannot be used.")
def base_rate(s):
    table = errors_of(s, pd.read_csv("income_statement.csv"), "forecast_errors(income)")
    compare(table, reference(file_records()), "errors", columns=["base_rate_forecast", "base_rate_error"])


@check("FINDINGS: the error statistics", concept="fin.forecast_humility",
       feedback="The medians are of the absolute errors; the share counts naive forecasts whose absolute error is at "
       "most 0.05; the 90th percentile is `Series.quantile(0.9)` of the absolute naive errors.")
def findings_numbers(s):
    found = s.findings(FIELDS)
    want = summary(reference(file_records()))
    for key, value in want.items():
        expect.close(float(found[key]), value, tol=1e-9, rel=1e-9, what=f"FINDINGS[{key!r}]")


@check("FINDINGS: the method chosen by the stated rule", concept="fin.forecast_humility",
       feedback="Apply the rule as written: compare the two medians of absolute errors, and name a method only if they "
       "differ by at least 0.005.")
def findings_method(s):
    found = s.findings(FIELDS)
    want = summary(reference(file_records()))
    gap = abs(want["naive_mae"] - want["base_rate_mae"])
    expected = "too close to call" if gap < 0.005 else ("naive" if want["naive_mae"] < want["base_rate_mae"] else "base rate")
    expect.true(found["better_method"] == expected, f"`FINDINGS['better_method']` should be {expected!r}; it is {found['better_method']!r}.")


@check("FINDINGS come from your own forecast_errors", category="quality", concept="fin.forecast_humility",
       feedback="Compute the findings from the table your function returns, so that the report and the analysis "
       "cannot drift apart.")
def findings_reproduce(s):
    found = s.findings(FIELDS)
    table = errors_of(s, pd.read_csv("income_statement.csv"), "forecast_errors(income)")
    expect.close(float(found["naive_mae"]), float(table["naive_error"].abs().median()), tol=1e-12, what="FINDINGS['naive_mae']")
    expect.close(float(found["base_rate_mae"]), float(table["base_rate_error"].abs().median()), tol=1e-12, what="FINDINGS['base_rate_mae']")


@check("The income statements are not changed", category="quality", concept="fin.driver_forecasting",
       feedback="Pivot or filter into new tables; never add columns to the DataFrame you were given.")
def no_mutation(s):
    s.expect_no_mutation("forecast_errors", pd.read_csv("income_statement.csv"))


@check("Hidden check", hidden=True, category="edge", concept="fin.forecast_humility",
       feedback="A hidden universe has companies that listed late or stopped reporting, so some origins lack the year "
       "before or the year after. Such forecasts cannot be made or scored; a company with growth in the origin year "
       "still counts towards the base rate even if it cannot be scored.")
def gaps(s):
    records = []
    data = {"AAA": {2020: 100, 2021: 110, 2022: 115, 2023: 120, 2024: 130},
            "BBB": {2021: 50, 2022: 60, 2023: 66, 2024: 70},
            "CCC": {2020: 200, 2021: 190, 2022: 210},
            "DDD": {2020: 80, 2022: 90, 2023: 99, 2024: 95},
            "EEE": {2022: 40, 2023: 52, 2024: 50}}
    for t, years in data.items():
        records += [(t, y, float(r)) for y, r in years.items()]
    frame = pd.DataFrame(records, columns=["ticker", "fiscal_year", "revenue_m"]).sample(frac=1.0, random_state=20261201)
    compare(errors_of(s, frame, "forecast_errors(...) on a hidden universe"), reference(records), "errors")


@check("Hidden check", hidden=True, category="correctness", concept="fin.point_in_time_fundamentals",
       feedback="A hidden universe is built so that the growth of the year being forecast differs sharply from the growth "
       "of the origin year. A base rate that peeks at the target year's growth gives the wrong forecast.")
def lookahead(s):
    records = []
    for k, t in enumerate(["AAA", "BBB", "CCC", "DDD"]):
        base = 100.0 + 10 * k
        path = [base, base * (1.02 + 0.01 * k), base * (1.02 + 0.01 * k) * (1.30 - 0.02 * k)]
        records += [(t, 2023 + i, r) for i, r in enumerate(path)]
    frame = pd.DataFrame(records, columns=["ticker", "fiscal_year", "revenue_m"])
    compare(errors_of(s, frame, "forecast_errors(...) on a hidden universe"), reference(records), "errors")
