import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect

COLUMNS = ["revenue", "ebitda", "d_and_a", "ebit", "nopat", "capex", "change_nwc", "fcff"]
BKL = {"growth": [0.09, 0.08, 0.07, 0.06, 0.05], "ebitda_margin": 0.175, "da_pct": 0.0467,
       "capex_pct": 0.063, "nwc_pct": 0.12, "tax_rate": 0.265}


def reference(base_year, revenue0, nwc0, d):
    """Independent route: one year at a time in a loop."""
    rows, revenue, nwc = {}, revenue0, nwc0
    for k, g in enumerate(d["growth"], start=1):
        revenue = revenue * (1 + g)
        ebitda = d["ebitda_margin"] * revenue
        da = d["da_pct"] * revenue
        ebit = ebitda - da
        nopat = ebit * (1 - d["tax_rate"])
        capex = d["capex_pct"] * revenue
        new_nwc = d["nwc_pct"] * revenue
        change = new_nwc - nwc
        nwc = new_nwc
        rows[base_year + k] = [revenue, ebitda, da, ebit, nopat, capex, change, nopat + da - capex - change]
    return pd.DataFrame.from_dict(rows, orient="index", columns=COLUMNS)


def table_of(s, *args, what):
    out = s.call("forecast_fcff", *args)
    if not isinstance(out, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {type(out).__name__}.")
    return out


def compare(out, ref, what, columns=COLUMNS):
    expect.equal([int(y) for y in out.index], list(ref.index), what=f"list({what}.index)")
    for column in columns:
        if column not in out.columns:
            raise CheckFailed(f"`{what}` has no column {column!r}.")
        for year in ref.index:
            expect.close(float(out.loc[year, column]), float(ref.loc[year, column]), rel=1e-9, tol=1e-9,
                         what=f'{what}.loc[{year}, "{column}"]')


# Faulty versions for the player's tests -------------------------------------------------------------
def pv_year_zero(fcff, wacc):
    years = np.arange(0, len(fcff))
    return float((np.asarray(fcff, dtype=float) / (1 + wacc) ** years).sum())


def _faulty_forecast(nwc_level=False, capex_added=False):
    def forecast(base_year, base_revenue, base_nwc, drivers):
        table = reference(base_year, base_revenue, base_nwc, drivers)
        if nwc_level:
            table["change_nwc"] = drivers["nwc_pct"] * table["revenue"]
        if capex_added:
            table["fcff"] = table["nopat"] + table["d_and_a"] + table["capex"] - table["change_nwc"]
        else:
            table["fcff"] = table["nopat"] + table["d_and_a"] - table["capex"] - table["change_nwc"]
        return table
    return forecast


@check(
    "BKL: Eleanor's base case, FY2026 to FY2030",
    concept="val.explicit_forecast",
    feedback="Grow revenue year by year, derive every other line from that year's revenue, and take the change in "
    "NWC against the year before, starting from the base year's NWC.",
)
def bkl(s):
    what = "forecast_fcff(2025, 1242.97, 148.76, drivers)"
    compare(table_of(s, 2025, 1242.97, 148.76, dict(BKL), what=what), reference(2025, 1242.97, 148.76, BKL), what)


@check(
    "The eight columns, in order, indexed by fiscal year",
    concept="val.explicit_forecast",
    feedback="The brief fixes the column names and their order, and the index runs from the year after the base "
    "year, one row per growth rate.",
)
def shape(s):
    out = table_of(s, 2025, 1242.97, 148.76, dict(BKL), what="forecast_fcff(2025, ...)")
    expect.equal(list(out.columns), COLUMNS, what="list(table.columns)")
    expect.equal([int(y) for y in out.index], [2026, 2027, 2028, 2029, 2030], what="list(table.index)")


@check(
    "The first year's change in NWC is measured from the base year",
    category="edge",
    concept="fin.driver_forecasting",
    feedback="NWC absorbs cash only when it grows. In the first forecast year, the change is that year's NWC less "
    "the base year's actual NWC, `base_nwc`, not the whole level.",
)
def first_nwc(s):
    out = table_of(s, 2025, 1242.97, 148.76, dict(BKL), what="forecast_fcff(2025, ...)")
    expect.close(float(out.iloc[0]["change_nwc"]), 0.12 * 1242.97 * 1.09 - 148.76, rel=1e-9,
                 what='table.loc[2026, "change_nwc"]')


@check(
    "pv_of_forecast: BKL's five years at 14.4%",
    concept="val.present_value",
    feedback="The first cash flow is one year away, whatever year labels it: discount by (1 + wacc) to the powers "
    "1, 2, 3 and so on.",
)
def bkl_pv(s):
    ref = reference(2025, 1242.97, 148.76, BKL)["fcff"]
    expected = sum(v / 1.144 ** k for k, v in enumerate(ref, start=1))
    got = s.call("pv_of_forecast", ref.copy(), 0.144)
    expect.close(got, expected, rel=1e-9, what='pv_of_forecast(table["fcff"], 0.144)')


@check("drivers is not changed", category="quality", concept="val.explicit_forecast")
def no_mutation(s):
    s.expect_no_mutation("forecast_fcff", 2025, 1242.97, 148.76, {**BKL, "growth": list(BKL["growth"])})


@check(
    "Your tests pass on your own code",
    category="quality",
    concept="se.unit_tests",
    feedback="Every `test_` function must pass against a correct implementation. A test that fails on correct code "
    "asserts something that is not true: check its expected value by hand.",
)
def tests_pass(s):
    expect.true(len(s.tests()) >= 3, f"Write at least three test functions; I found {len(s.tests())}.")
    s.expect_tests_pass()


@check(
    "Your tests catch a first year discounted by zero years",
    concept="se.unit_tests",
    feedback="Assert the present value of a cash flow you can work out by hand: 110 one year away at 10% is 100. An "
    "implementation that leaves the first year undiscounted gives 110.",
)
def catches_year_zero(s):
    s.expect_tests_catch("pv_of_forecast", pv_year_zero, "discounts the first cash flow by zero years")


@check(
    "Your tests catch an NWC level used as a change",
    concept="se.unit_tests",
    feedback="Write a case where revenue grows and check `change_nwc` itself: with NWC at 10% of revenue, revenue "
    "rising from 100 to 110 absorbs 1, not 11.",
)
def catches_nwc_level(s):
    s.expect_tests_catch("forecast_fcff", _faulty_forecast(nwc_level=True), "uses this year's NWC as its change")


@check(
    "Your tests catch capex added instead of subtracted",
    concept="se.unit_tests",
    feedback="Assert an FCFF you have worked out by hand from small numbers, or that more capex lowers FCFF by the "
    "same amount. A test that only checks revenue cannot see this mistake.",
)
def catches_capex(s):
    s.expect_tests_catch("forecast_fcff", _faulty_forecast(capex_added=True), "adds capex to the cash flow")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.explicit_forecast",
    feedback="A hidden case forecasts three years from a different base year, with growth that falls and then "
    "recovers, and discounts cash flows labelled with later years. Nothing about BKL, five years or FY2025 should be "
    "fixed in your functions.",
)
def hidden_case(s):
    drivers = {"growth": [0.04, -0.02, 0.06], "ebitda_margin": 0.15, "da_pct": 0.0426, "capex_pct": 0.05,
               "nwc_pct": 0.147, "tax_rate": 0.2145}
    what = "forecast_fcff on a hidden case"
    out = table_of(s, 2024, 410.41, 60.29, drivers, what=what)
    ref = reference(2024, 410.41, 60.29, drivers)
    compare(out, ref, what)
    labelled = pd.Series([30.0, 32.0, 35.0], index=[2031, 2032, 2033])
    expect.close(s.call("pv_of_forecast", labelled, 0.1395), sum(v / 1.1395 ** k for k, v in enumerate([30.0, 32.0, 35.0], start=1)),
                 rel=1e-9, what="pv_of_forecast on a hidden case")
