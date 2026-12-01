import csv
import math

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short

COLUMNS = ["dso_change", "dio_change", "dpo_change", "accrual_change",
           "receivables_flag", "inventory_flag", "payables_flag", "accrual_flag", "flags"]
CHANGES = {"dso": "dso_change", "dio": "dio_change", "dpo": "dpo_change", "accrual_ratio": "accrual_change"}
NAN = math.nan


# ---- an independent reference ------------------------------------------------------------------------


def rows(name):
    with open(name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def div(top, bottom):
    return top / bottom if bottom > 0 else NAN


def reference_metrics():
    """The quality measures as a DataFrame, computed from the raw rows."""
    bal = {(r["ticker"], int(r["fiscal_year"])): r for r in rows("balance_sheet.csv")}
    cfo = {(r["ticker"], int(r["fiscal_year"])): float(r["cash_from_operations_m"]) for r in rows("cash_flow.csv")}
    sector = {r["ticker"]: r["sector"] for r in rows("securities.csv")}
    out = {}
    for r in rows("income_statement.csv"):
        t, y = r["ticker"], int(r["fiscal_year"])
        b, prev = bal[(t, y)], bal[(t, y - 1)]
        avg = (float(b["total_assets_m"]) + float(prev["total_assets_m"])) / 2
        fin = sector[t] == "Financials"
        cogs = float(r["cost_of_sales_m"])
        out[(t, y)] = {
            "accrual_ratio": div(float(r["net_income_m"]) - cfo[(t, y)], avg),
            "cash_conversion": div(cfo[(t, y)], float(r["net_income_m"])),
            "dso": NAN if fin else div(float(b["receivables_m"]) * 365, float(r["revenue_m"])),
            "dio": NAN if fin else div(float(b["inventory_m"]) * 365, cogs),
            "dpo": NAN if fin else div(float(b["payables_m"]) * 365, cogs),
        }
    frame = pd.DataFrame.from_dict(out, orient="index")
    frame.index = pd.MultiIndex.from_tuples(frame.index, names=["ticker", "fiscal_year"])
    return frame.sort_index()


def quantile(values, q):
    """Linear-interpolation quantile, as pandas computes it, of the defined values."""
    v = sorted(x for x in values if not math.isnan(x))
    pos = (len(v) - 1) * q
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


def reference_flags(metrics, fiscal_year=2025, days_threshold=15.0):
    data = metrics.to_dict("index")
    tickers = sorted({t for t, _ in data})
    out = {}
    for t in tickers:
        row = {}
        for measure, column in CHANGES.items():
            latest = data.get((t, fiscal_year), {}).get(measure, NAN)
            earlier = [v[measure] for (tt, y), v in data.items() if tt == t and y < fiscal_year and not math.isnan(v[measure])]
            row[column] = latest - sum(earlier) / len(earlier) if earlier and not math.isnan(latest) else NAN
        out[t] = row
    q1 = quantile([r["accrual_change"] for r in out.values()], 0.25)
    q3 = quantile([r["accrual_change"] for r in out.values()], 0.75)
    fence = q3 + 1.5 * (q3 - q1)
    for row in out.values():
        row["receivables_flag"] = bool(row["dso_change"] > days_threshold)
        row["inventory_flag"] = bool(row["dio_change"] > days_threshold)
        row["payables_flag"] = bool(row["dpo_change"] > days_threshold)
        row["accrual_flag"] = bool(row["accrual_change"] > fence)
        row["flags"] = sum(row[f] for f in ["receivables_flag", "inventory_flag", "payables_flag", "accrual_flag"])
    return out


def consumer_metrics():
    metrics = reference_metrics()
    consumer = [r["ticker"] for r in rows("securities.csv") if r["sector"].startswith("Consumer")]
    return metrics[metrics.index.get_level_values("ticker").isin(consumer)]


def flags_of(s, metrics, what, **kwargs):
    table = s.call("red_flags", metrics, **kwargs)
    expect.true(isinstance(table, pd.DataFrame), f"`{what}` should return a DataFrame; it returned {short(table)}.")
    expect.true(list(table.columns) == COLUMNS, f"`{what}` should have the columns {COLUMNS}; it has {list(table.columns)}.")
    return table


def compare(table, expected, what, columns=COLUMNS):
    expect.true([str(t) for t in table.index] == sorted(expected),
                f"`{what}` should have one row per company in `metrics`, sorted by ticker; its index is {short(list(table.index))}.")
    for t in sorted(expected):
        for c in columns:
            want, got = expected[t][c], table.loc[t, c]
            label = f"{what}.loc[{t!r}, {c!r}]"
            if isinstance(want, bool):
                shown = bool(got) if type(got).__name__ in ("bool", "bool_") else got
                expect.true(bool(got) == want and type(got).__name__ in ("bool", "bool_"), f"`{label}` should be {want}; it is {shown!r}.")
            elif isinstance(want, int):
                expect.true(not isinstance(got, (bool, np.bool_)) and int(got) == want and float(got) == want, f"`{label}` should be {want}; it is {got!r}.")
            elif math.isnan(want):
                expect.true(math.isnan(float(got)), f"`{label}` should be NaN; it is {got!r}.")
            else:
                expect.close(float(got), want, tol=1e-9, rel=1e-9, what=label)


# ---- checks ------------------------------------------------------------------------------------------


@check("The consumer book: changes against each company's own earlier years", concept="fin.working_capital",
       feedback="Each change is the FY2025 value minus the mean of the company's FY2021 to FY2024 values, in days "
       "for DSO, DIO and DPO and as a decimal for the accrual ratio.")
def consumer_changes(s):
    table = flags_of(s, consumer_metrics(), "red_flags(metrics)")
    compare(table, reference_flags(consumer_metrics()), "flags", columns=COLUMNS[:4])


@check("Flags are bools and the count is an int", category="quality", concept="fin.red_flags",
       feedback="A flag answers yes or no: a comparison such as `change > threshold` already gives a bool Series. "
       "The count is the number of True flags, as an int.")
def types(s):
    table = flags_of(s, consumer_metrics(), "red_flags(metrics)")
    for c in COLUMNS[4:8]:
        expect.true(table[c].dtype == bool, f"Column `{c}` should hold bools; it is {table[c].dtype}.")
    expect.true(pd.api.types.is_integer_dtype(table["flags"]), f"Column `flags` should hold ints; it is {table['flags'].dtype}.")


@check("Only Tamar Homeware is flagged: inventory, payables and accruals", concept="fin.red_flags",
       feedback="Days flags compare each change with `days_threshold`. The accrual flag compares each company's "
       "change with Q3 + 1.5 x (Q3 - Q1) of the changes of the companies in `metrics`.")
def tamar(s):
    compare(flags_of(s, consumer_metrics(), "red_flags(metrics)"), reference_flags(consumer_metrics()), "flags")


@check("The threshold is a parameter", concept="fin.red_flags",
       feedback="Use `days_threshold` as given: with a threshold of 40 days, a 32-day rise in DIO is not flagged.")
def threshold(s):
    table = flags_of(s, consumer_metrics(), "red_flags(metrics, days_threshold=40.0)", days_threshold=40.0)
    compare(table, reference_flags(consumer_metrics(), days_threshold=40.0), "flags_40")


@check("Another year: FY2024 against FY2021 to FY2023", concept="fin.working_capital",
       feedback="`fiscal_year` is the year being judged; the baseline is the mean of the years before it, so FY2025 "
       "plays no part in a FY2024 check.")
def other_year(s):
    table = flags_of(s, consumer_metrics(), "red_flags(metrics, fiscal_year=2024)", fiscal_year=2024)
    compare(table, reference_flags(consumer_metrics(), fiscal_year=2024), "flags_2024")


@check("The fence comes from the companies given, and undefined changes raise no flag", category="edge",
       concept="ds.outlier_rules",
       feedback="Compute the quartiles from the `accrual_change` values of the companies in `metrics`, skipping "
       "undefined ones. A company whose change is undefined (no days for a financial company) raises no flag.")
def whole_universe(s):
    metrics = reference_metrics()
    table = flags_of(s, metrics, "red_flags(all_metrics)")
    compare(table, reference_flags(metrics), "flags_all")
    expect.true(not bool(table.loc["GRB", ["receivables_flag", "inventory_flag", "payables_flag"]].any()),
                "Garrowby Bank has no working-capital days, so it raises no days flag.")


@check("Only rises are flagged, against a fence from the companies given", category="edge", concept="ds.outlier_rules",
       feedback="A red flag is a rise: more days of receivables, stock or supplier credit than usual. A fall in days "
       "is not flagged. The accrual fence is computed from the changes of the companies in `metrics` alone.")
def falls_and_small_groups(s):
    data = {}
    for k, t in enumerate(["AAA", "BBB", "CCC", "DDD", "EEE"]):
        for y in (2023, 2024, 2025):
            dso = 60.0 - (30.0 if (t == "AAA" and y == 2025) else 0.0)
            dpo = 50.0 + (20.0 if (t == "BBB" and y == 2025) else 0.0) - (25.0 if (t == "CCC" and y == 2025) else 0.0)
            acc = -0.02 + 0.001 * k + (0.03 if (t == "EEE" and y == 2025) else 0.0)
            data[(t, y)] = {"accrual_ratio": acc, "cash_conversion": 1.2, "dso": dso, "dio": 40.0, "dpo": dpo}
    metrics = pd.DataFrame.from_dict(data, orient="index")
    metrics.index = pd.MultiIndex.from_tuples(metrics.index, names=["ticker", "fiscal_year"])
    metrics = metrics.sort_index()
    table = flags_of(s, metrics, "red_flags(five_invented_companies)")
    compare(table, reference_flags(metrics), "flags")


@check("The metrics table is not changed", category="quality", concept="fin.red_flags",
       feedback="Build a new table; do not add columns to `metrics`.")
def no_mutation(s):
    s.expect_no_mutation("red_flags", consumer_metrics())
