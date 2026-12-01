import csv
import math

import pandas as pd
from qcheck import CheckFailed, check, expect, short

COLUMNS = ["beat", "revenue_growth", "receivables_growth", "dso", "accrual_ratio",
           "underlying_operating_profit", "underlying_beat", "receivables_flag"]
NAN = math.nan


# ---- an independent reference in plain Python --------------------------------------------------------


def label_key(label):
    return int(label[:4]), int(label[-1])


def reference(records):
    by = {r["quarter"]: {k: (v if k == "quarter" else float(v)) for k, v in r.items()} for r in records}
    out = {}
    for label in sorted(by, key=label_key):
        r = by[label]
        year, q = label_key(label)
        then = by.get(f"{year - 1}Q{q}")
        before = by.get(f"{year - 1}Q4" if q == 1 else f"{year}Q{q - 1}")
        rev_g = r["revenue_m"] / then["revenue_m"] - 1 if then else NAN
        rec_g = r["receivables_m"] / then["receivables_m"] - 1 if then else NAN
        one_offs = r["impairment_m"] - r["other_operating_income_m"]
        out[label] = {
            "beat": r["eps"] - r["consensus_eps"],
            "revenue_growth": rev_g,
            "receivables_growth": rec_g,
            "dso": r["receivables_m"] / r["revenue_m"] * 91.25,
            "accrual_ratio": (r["net_income_m"] - r["cash_from_operations_m"]) / ((r["total_assets_m"] + before["total_assets_m"]) / 2) if before else NAN,
            "underlying_operating_profit": r["operating_profit_m"] + one_offs,
            "underlying_beat": (r["net_income_m"] + one_offs * 0.75) / r["shares_m"] - r["consensus_eps"],
            "receivables_flag": bool(then) and (rec_g - rev_g) > 0.05,
        }
    return out


def ribble_records():
    with open("ribble_quarters.csv", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def report_of(s, frame, what):
    table = s.call("quarterly_quality", frame)
    expect.true(isinstance(table, pd.DataFrame), f"`{what}` should return a DataFrame; it returned {short(table)}.")
    expect.true(list(table.columns) == COLUMNS, f"`{what}` should have the columns {COLUMNS}; it has {list(table.columns)}.")
    return table


def compare(table, expected, what, columns=COLUMNS):
    got_index = [str(q) for q in table.index]
    expect.true(got_index == list(expected),
                f"`{what}` should have one row per quarter, sorted: {list(expected)[:3]}... Its index is {short(got_index)}.")
    for label, row in expected.items():
        for c in columns:
            want, got = row[c], table.loc[label, c]
            where = f"{what}.loc[{label!r}, {c!r}]"
            if isinstance(want, bool):
                expect.true(type(got).__name__ in ("bool", "bool_") and bool(got) == want, f"`{where}` should be {want}; it is {got!r}.")
            elif math.isnan(want):
                expect.true(math.isnan(float(got)), f"`{where}` should be NaN; it is {got!r}.")
            else:
                expect.close(float(got), want, tol=1e-9, rel=1e-9, what=where)


def invented(labels, gain=None, impairment=None, receivables_boost=0.0):
    """A clean quarterly file for an invented company, with optional one-offs and a receivables build."""
    rows = []
    for k, label in enumerate(labels):
        revenue = 50.0 + 2.0 * k
        receivables = revenue * (0.6 + receivables_boost * k)
        ooi = gain.get(label, 0.0) if gain else 0.0
        imp = impairment.get(label, 0.0) if impairment else 0.0
        op = revenue * 0.2 + ooi - imp
        ni = op * 0.75
        rows.append({"quarter": label, "revenue_m": revenue, "operating_profit_m": op, "other_operating_income_m": ooi,
                     "impairment_m": imp, "net_income_m": ni, "cash_from_operations_m": ni + 1.5,
                     "receivables_m": receivables, "total_assets_m": 300.0 + 5.0 * k, "shares_m": 50.0,
                     "consensus_eps": round(ni / 50.0, 2) - 0.02, "eps": round(ni / 50.0, 2)})
    return rows


# ---- checks ------------------------------------------------------------------------------------------


@check("Ribble's beats, DSO and underlying operating profit", concept="fin.one_offs",
       feedback="`beat` is reported EPS minus consensus. DSO is receivables over revenue times 365 / 4. Underlying "
       "operating profit adds back impairments and takes out one-off gains.")
def ribble_basics(s):
    table = report_of(s, pd.read_csv("ribble_quarters.csv"), "quarterly_quality(quarters)")
    compare(table, reference(ribble_records()), "report", columns=["beat", "dso", "underlying_operating_profit"])


@check("Growth against the same quarter a year earlier", concept="fin.red_flags",
       feedback="Compare each quarter with the quarter of the same label one year earlier. The first four quarters "
       "have no such quarter in the file, so their growth is NaN.")
def ribble_growth(s):
    table = report_of(s, pd.read_csv("ribble_quarters.csv"), "quarterly_quality(quarters)")
    compare(table, reference(ribble_records()), "report", columns=["revenue_growth", "receivables_growth"])


@check("The accrual ratio uses the previous quarter's assets", concept="fin.accrual_ratio",
       feedback="Divide net income minus operating cash flow by the mean of this quarter's and the previous quarter's "
       "total assets. The first quarter in the file has no previous quarter.")
def ribble_accruals(s):
    table = report_of(s, pd.read_csv("ribble_quarters.csv"), "quarterly_quality(quarters)")
    compare(table, reference(ribble_records()), "report", columns=["accrual_ratio"])


@check("Underlying beat: one-off items out of EPS after 25% tax", concept="fin.one_offs",
       feedback="Underlying net income is net income plus (impairment - other operating income) x 0.75. Divide by "
       "the shares, then subtract the consensus.")
def ribble_underlying_beat(s):
    table = report_of(s, pd.read_csv("ribble_quarters.csv"), "quarterly_quality(quarters)")
    compare(table, reference(ribble_records()), "report", columns=["underlying_beat"])
    expect.true(float(table.loc["2025Q4", "underlying_beat"]) < 0, "Without its disposal gain, Ribble missed the consensus in 2025Q4.")


@check("The receivables flag", concept="fin.red_flags",
       feedback="Flag a quarter when receivables grew more than five percentage points faster than revenue against the "
       "same quarter a year earlier. A quarter with no year-earlier comparison raises no flag. Flags are bools.")
def ribble_flags(s):
    table = report_of(s, pd.read_csv("ribble_quarters.csv"), "quarterly_quality(quarters)")
    compare(table, reference(ribble_records()), "report", columns=["receivables_flag"])


@check("Rows in any order give the same report, and the input is not changed", category="edge",
       concept="fin.accrual_ratio",
       feedback="Index by quarter and sort before comparing quarters. Work on a copy: do not set the index of the "
       "table you were given in place.")
def shuffled(s):
    frame = pd.read_csv("ribble_quarters.csv").sample(frac=1.0, random_state=20261201).reset_index(drop=True)
    s.expect_no_mutation("quarterly_quality", frame)
    compare(report_of(s, frame, "quarterly_quality(shuffled_quarters)"), reference(ribble_records()), "report")


@check("Hidden check", hidden=True, category="edge", concept="fin.red_flags",
       feedback="A hidden file has quarters missing. 'A year earlier' and 'the previous quarter' are quarters with "
       "particular labels; counting rows back finds the wrong quarter when one is missing.")
def gaps(s):
    labels = ["2023Q1", "2023Q2", "2023Q3", "2023Q4", "2024Q1", "2024Q3", "2024Q4", "2025Q1", "2025Q2", "2025Q3"]
    records = invented(labels, receivables_boost=0.01)
    compare(report_of(s, pd.DataFrame(records), "quarterly_quality(...) on a hidden file"), reference(records), "report")


@check("Hidden check", hidden=True, category="correctness", concept="fin.one_offs",
       feedback="A hidden company books a gain and an impairment, in different quarters and in the same quarter. "
       "Impairments are added back and gains taken out, both in operating profit and, after tax, in EPS.")
def one_offs(s):
    labels = [f"{y}Q{q}" for y in (2024, 2025) for q in (1, 2, 3, 4)]
    records = invented(labels, gain={"2024Q3": 4.0, "2025Q2": 2.5}, impairment={"2025Q1": 6.0, "2025Q2": 1.0})
    compare(report_of(s, pd.DataFrame(records), "quarterly_quality(...) on a hidden file"), reference(records), "report")
