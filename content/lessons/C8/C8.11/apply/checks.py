import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

TABLE = pd.read_csv("founder_variations.csv", parse_dates=["date"]).set_index("date")
FIELDS = {
    "choice": tuple(TABLE.columns),
    "development_sharpe": "number",
    "holdout_sharpe": "number",
    "all_sample_sharpe": "number",
    "holdout_positive": "bool",
    "explanation": "text",
}


def reference(table, development_rows=53, periods_per_year=12):
    if periods_per_year <= 0 or development_rows < 2 or len(table) - development_rows < 2:
        raise ValueError
    ordered = table.sort_index()
    development, holdout = ordered.iloc[:development_rows], ordered.iloc[development_rows:]
    scores = development.mean(axis=0) / development.std(axis=0, ddof=1) * math.sqrt(periods_per_year)
    sds = development.std(axis=0, ddof=1).to_numpy()
    candidates = [
        j for j, value in enumerate(scores.to_numpy())
        if np.isfinite(value) and sds[j] > 1e-14
    ]
    if not candidates:
        raise ValueError
    position = max(candidates, key=lambda j: (scores.iloc[j], -j))
    chosen = ordered.iloc[:, position]
    holdout_values = holdout.iloc[:, position]
    holdout_sd = holdout_values.std(ddof=1)
    holdout_sharpe = (
        np.nan
        if holdout_sd == 0 or np.isclose(holdout_sd, 0, atol=1e-14)
        else holdout_values.mean() / holdout_sd * math.sqrt(periods_per_year)
    )
    return {
        "choice": str(ordered.columns[position]),
        "development_sharpe": float(scores.iloc[position]),
        "holdout_sharpe": float(holdout_sharpe),
        "development_months": len(development),
        "holdout_months": len(holdout),
    }, chosen


def agree(s, table, label, rows=53, periods_per_year=12):
    got = s.call("locked_holdout", table, rows, periods_per_year)
    expected, _ = reference(table, rows, periods_per_year)
    expect.true(
        isinstance(got, dict) and set(got) == {
            "choice", "development_sharpe", "holdout_sharpe", "development_months", "holdout_months"
        },
        f"`locked_holdout({label})` should return exactly the five named fields; it returned {short(got)}.",
    )
    expect.equal(got["choice"], expected["choice"], what=f"locked_holdout({label})['choice']")
    for key in ("development_sharpe", "holdout_sharpe"):
        if np.isnan(expected[key]):
            expect.true(np.isnan(got[key]), f"locked_holdout({label})['{key}'] should be NaN.")
        else:
            expect.close(got[key], expected[key], kind="numerical",
                         what=f"locked_holdout({label})['{key}']")
    expect.equal(got["development_months"], expected["development_months"],
                 what=f"locked_holdout({label})['development_months']")
    expect.equal(got["holdout_months"], expected["holdout_months"],
                 what=f"locked_holdout({label})['holdout_months']")
    return expected


@check("The preregistered 53-month development, 12-month holdout", concept="qr.out_of_sample_discipline",
       feedback="Sort a copy by date, choose with only the first 53 rows, and score only the chosen column on the final 12.")
def founder_holdout(s):
    expected = agree(s, TABLE, "founder_variations")
    expect.equal(expected["choice"], "signal_q10_vw", what="the development winner")
    expect.close(expected["development_sharpe"], 1.145, tol=0.001, what="the development Sharpe")
    expect.close(expected["holdout_sharpe"], -0.634, tol=0.001, what="the holdout Sharpe")


@check("Row order changes neither the split nor the selection", category="edge",
       concept="qr.out_of_sample_discipline",
       feedback="Date order defines the holdout. Sorting a copy must select the same column when rows arrive backwards.")
def reversed_rows(s):
    agree(s, TABLE.iloc[::-1], "reversed founder table")


@check("Flat development columns are ineligible and ties keep column order", category="edge",
       concept="qr.data_snooping",
       feedback="Discard non-finite development Sharpe ratios; among equal maxima, the first column wins.")
def flat_and_tie(s):
    table = TABLE.iloc[:20, :4].copy()
    table.iloc[:, 0] = 0.0
    table.iloc[:, 2] = table.iloc[:, 1]
    agree(s, table, "flat first and tied second/third", rows=14, periods_per_year=12)


@check("A selected holdout with zero variation is undefined, not zero or infinite", category="edge",
       concept="qr.out_of_sample_discipline",
       feedback="If the chosen column is constant in the holdout, its sample standard deviation is zero, so return NaN.")
def zero_holdout_variation(s):
    table = TABLE.iloc[:20, :2].copy()
    table.iloc[14:, 0] = 0.01
    scores = table.iloc[:14].mean() / table.iloc[:14].std(ddof=1)
    winner = int(np.argmax(scores.to_numpy()))
    table.iloc[14:, winner] = 0.01
    agree(s, table, "constant selected holdout", rows=14, periods_per_year=12)


@check("FINDINGS reproduce the locked result", concept="qr.out_of_sample_discipline",
       feedback="Report the exact choice and figures from locked_holdout; the full-sample figure uses the same selected "
                "column over all rows, but it is not the evidence used to choose it.")
def findings(s):
    found = s.findings(FIELDS)
    expected, selected = reference(TABLE)
    full = float(selected.mean() / selected.std(ddof=1) * math.sqrt(12))
    expect.equal(found["choice"], expected["choice"], what='FINDINGS["choice"]')
    expect.close(found["development_sharpe"], expected["development_sharpe"], kind="numerical",
                 what='FINDINGS["development_sharpe"]')
    expect.close(found["holdout_sharpe"], expected["holdout_sharpe"], kind="numerical",
                 what='FINDINGS["holdout_sharpe"]')
    expect.close(found["all_sample_sharpe"], full, kind="numerical", what='FINDINGS["all_sample_sharpe"]')
    expect.true(not found["holdout_positive"],
                "The locked holdout Sharpe ratio is negative; it does not support the development winner.")


@check("report.md states the locked figures and limitations", concept="qr.backtest_overfitting",
       feedback="Write the four named sections, state the selected column and the development, holdout and full-sample "
                "Sharpe ratios, and include the required Limitations caveat.")
def report(s):
    expected, selected = reference(TABLE)
    full = float(selected.mean() / selected.std(ddof=1) * math.sqrt(12))
    s.report(["Hypothesis", "Method", "Results", "Limitations"])
    s.expect_figures_reported({
        "the development Sharpe ratio": expected["development_sharpe"],
        "the holdout Sharpe ratio": expected["holdout_sharpe"],
        "the full-sample Sharpe ratio": full,
    })


@check("No argument is changed", category="quality", concept="qr.out_of_sample_discipline",
       feedback="Sort and slice copies; the dated return table must still have its original rows and columns.")
def no_mutation(s):
    s.expect_no_mutation("locked_holdout", TABLE.copy(), 53, 12)


@check("A hidden split uses another date range", hidden=True, category="correctness",
       concept="qr.out_of_sample_discipline",
       feedback="Use the requested development-row count and annualisation frequency rather than hard-coding 53, 12 or "
                "the founder column name.")
def other_split(s):
    agree(s, TABLE.iloc[5:55, :12], "a hidden development split", rows=24, periods_per_year=4)


@check("A hidden input has no finite development Sharpe ratio", hidden=True, category="edge",
       concept="qr.data_snooping",
       feedback="If every development column is flat, selection cannot be rescued by a column name or a NaN; raise "
                "ValueError.")
def all_flat(s):
    table = pd.DataFrame(0.01, index=pd.date_range("2032-01-31", periods=12, freq="ME"),
                         columns=["one", "two", "three"])
    expect.raises(ValueError, s.fn("locked_holdout"), table, 8, 12)
