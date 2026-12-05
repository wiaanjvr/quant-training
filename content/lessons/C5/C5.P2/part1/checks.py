import numpy as np
import pandas as pd

from qcheck import check, expect, short

ROWS = pd.read_csv("quarter_holdings.csv")


def reference(rows):
    groups = sorted(rows["sector"].unique())
    pw = np.array([rows.loc[rows["sector"] == g, "portfolio_weight"].sum() for g in groups], dtype=float)
    bw = np.array([rows.loc[rows["sector"] == g, "benchmark_weight"].sum() for g in groups], dtype=float)
    pr = np.array(
        [
            np.dot(
                rows.loc[rows["sector"] == g, "portfolio_weight"],
                rows.loc[rows["sector"] == g, "portfolio_local_return"],
            )
            / pw[i]
            for i, g in enumerate(groups)
        ],
        dtype=float,
    )
    br = np.array(
        [
            np.dot(
                rows.loc[rows["sector"] == g, "benchmark_weight"],
                rows.loc[rows["sector"] == g, "benchmark_local_return"],
            )
            / bw[i]
            for i, g in enumerate(groups)
        ],
        dtype=float,
    )
    portfolio = float(pw @ pr)
    benchmark = float(bw @ br)
    effects = pd.DataFrame(
        {
            "allocation": (pw - bw) * (br - benchmark),
            "selection": bw * (pr - br),
            "interaction": (pw - bw) * (pr - br),
        },
        index=groups,
    )
    return portfolio, benchmark, effects


def result(s, rows, label):
    got = s.call("brinson_attribution", rows)
    required = {"portfolio_return", "benchmark_return", "active_return", "effects"}
    expect.true(
        isinstance(got, dict) and required <= set(got),
        f"`brinson_attribution({label})` should return portfolio_return, benchmark_return, active_return and effects; "
        f"it returned {short(got)}.",
    )
    effects = got["effects"]
    expect.true(
        isinstance(effects, pd.DataFrame)
        and list(effects.index) == sorted(rows["sector"].unique())
        and list(effects.columns) == ["allocation", "selection", "interaction"],
        f"`brinson_attribution({label})['effects']` should be one row per sector in alphabetical order with allocation, "
        f"selection and interaction; it is {short(effects)}.",
    )
    portfolio, benchmark, expected = reference(rows)
    expect.close(got["portfolio_return"], portfolio, kind="closed_form", what=f"brinson_attribution({label}) portfolio return")
    expect.close(got["benchmark_return"], benchmark, kind="closed_form", what=f"brinson_attribution({label}) benchmark return")
    expect.close(got["active_return"], portfolio - benchmark, kind="closed_form", what=f"brinson_attribution({label}) active return")
    for sector in expected.index:
        for column in expected.columns:
            expect.close(
                float(effects.loc[sector, column]),
                float(expected.loc[sector, column]),
                kind="closed_form",
                what=f"brinson_attribution({label}) {sector} {column}",
            )
    expect.close(float(effects.to_numpy(float).sum()), float(got["active_return"]), kind="closed_form",
                 what=f"brinson_attribution({label}) effects sum")
    return got


@check("The Marchand quarter", concept="port.brinson_attribution",
       feedback="Group each sector's start weights and weighted local returns, then apply allocation, selection and "
       "interaction against the benchmark total. Every line is a decimal.")
def marchands(s):
    got = result(s, ROWS, "quarter_holdings")
    expect.close(got["portfolio_return"], 0.0393, tol=1e-12, what="Marchand portfolio return")
    expect.close(got["benchmark_return"], 0.0316, tol=1e-12, what="Marchand benchmark return")


@check("The three effect totals", concept="port.brinson_attribution",
       feedback="Allocation uses the benchmark sector return relative to the benchmark total; selection uses benchmark "
       "weight; interaction uses the weight gap and the return gap.")
def totals(s):
    got = result(s, ROWS, "quarter_holdings")
    totals = got["effects"].sum()
    expect.close(float(totals["allocation"]), 0.0023, tol=1e-12, what="total allocation")
    expect.close(float(totals["selection"]), 0.002883333333333, tol=1e-12, what="total selection")
    expect.close(float(totals["interaction"]), 0.002516666666667, tol=1e-12, what="total interaction")


@check("Rows may arrive in any order", category="edge", concept="ds.pandas_groupby",
       feedback="Group and align by sector label, then sort the sector index. The order of holdings in the input is not a "
       "return-allocation rule.")
def shuffled(s):
    result(s, ROWS.sample(frac=1, random_state=20261205).reset_index(drop=True), "shuffled quarter")


@check("Weights that do not describe a portfolio are refused", category="edge", concept="port.portfolio_return",
       feedback="Both portfolios must be fully invested for these weighted returns: refuse a weight sum away from one.")
def invalid_weights(s):
    bad = ROWS.copy()
    bad.loc[0, "portfolio_weight"] += 0.01
    expect.raises(ValueError, s.fn("brinson_attribution"), bad, what="brinson_attribution(rows whose portfolio weights do not sum to one)")


@check("The input table is unchanged", category="quality", concept="port.brinson_attribution",
       feedback="Build group tables without sorting or rewriting the caller's DataFrame in place.")
def no_mutation(s):
    s.expect_no_mutation("brinson_attribution", ROWS.copy())


def without_interaction(rows):
    got = brinson_attribution_for_tests(rows)
    got["effects"]["interaction"] = 0.0
    return got


def wrong_allocation(rows):
    got = brinson_attribution_for_tests(rows)
    groups = sorted(rows["sector"].unique())
    bw = np.array([rows.loc[rows["sector"] == g, "benchmark_weight"].sum() for g in groups])
    pw = np.array([rows.loc[rows["sector"] == g, "portfolio_weight"].sum() for g in groups])
    pr = np.array([
        np.dot(rows.loc[rows["sector"] == g, "portfolio_weight"], rows.loc[rows["sector"] == g, "portfolio_local_return"]) / pw[i]
        for i, g in enumerate(groups)
    ])
    benchmark = got["benchmark_return"]
    got["effects"]["allocation"] = pd.Series((pw - bw) * (pr - benchmark), index=groups)
    return got


def brinson_attribution_for_tests(rows):
    portfolio, benchmark, effects = reference(rows)
    return {"portfolio_return": portfolio, "benchmark_return": benchmark, "active_return": portfolio - benchmark, "effects": effects}


@check("Your tests pass on your implementation", category="quality", concept="se.unit_tests",
       feedback="A hand-worked test should assert a number or an identity from a small table. If the correct implementation "
       "fails one, check that calculation first.")
def tests_pass(s):
    s.expect_tests_pass()


@check("Your tests detect a missing interaction term", category="quality", concept="se.unit_tests",
       feedback="Include a table where an overweight sector also has a different return: dropping interaction then breaks "
       "the reconciliation and the sector line.")
def catches_interaction(s):
    s.expect_tests_catch("brinson_attribution", without_interaction, "drops interaction")


@check("Your tests detect allocation on the wrong returns", category="quality", concept="se.unit_tests",
       feedback="Compare at least one allocation line with a hand-worked value using the benchmark sector return relative "
       "to the benchmark total.")
def catches_allocation(s):
    s.expect_tests_catch("brinson_attribution", wrong_allocation, "uses the portfolio sector return for allocation")


@check("Hidden check", hidden=True, category="edge", concept="port.brinson_attribution",
       feedback="A hidden two-sector table with a negative return and a negative active weight. The identities still hold "
       "when a portfolio is underweight a sector or its return is a loss.")
def hidden_negative(s):
    rows = pd.DataFrame(
        [
            ("Cyclicals", "A", 0.25, 0.40, -0.08, -0.05),
            ("Cyclicals", "B", 0.15, 0.20, -0.02, -0.01),
            ("Defensives", "C", 0.60, 0.40, 0.03, 0.04),
        ],
        columns=["sector", "ticker", "portfolio_weight", "benchmark_weight", "portfolio_local_return", "benchmark_local_return"],
    )
    result(s, rows, "hidden negative period")


@check("Hidden check", hidden=True, category="edge", concept="port.portfolio_return",
       feedback="A hidden four-sector table with a zero benchmark weight in one sector is not a valid Brinson input: a "
       "benchmark group return is undefined. Raise ValueError rather than inventing zero.")
def hidden_zero_group(s):
    rows = pd.DataFrame(
        [
            ("One", "A", 0.25, 0.35, 0.02, 0.01),
            ("Two", "B", 0.25, 0.25, 0.03, 0.02),
            ("Three", "C", 0.25, 0.40, 0.04, 0.03),
            ("Four", "D", 0.25, 0.00, 0.05, 0.00),
        ],
        columns=["sector", "ticker", "portfolio_weight", "benchmark_weight", "portfolio_local_return", "benchmark_local_return"],
    )
    expect.raises(ValueError, s.fn("brinson_attribution"), rows, what="brinson_attribution(hidden table with an empty benchmark sector)")
