import math

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short

COLUMNS = ["revenue_m", "gross_profit_m", "ebitda_m", "operating_profit_m", "pre_tax_income_m", "tax_expense_m", "net_income_m"]
DRIVERS = {"gross_margin": 0.42, "opex_ratio": 0.29, "da_ratio": 0.025, "interest_m": 6.0, "tax_rate": 0.25}


def reference(revenue_m, growth, drivers, base_year):
    """Year by year in plain Python: an independent route to the same numbers."""
    out, revenue = {}, revenue_m
    for k, g in enumerate(growth):
        revenue = revenue * (1 + g)
        gross = revenue * drivers["gross_margin"]
        ebitda = gross - revenue * drivers["opex_ratio"]
        operating = ebitda - revenue * drivers["da_ratio"]
        pre_tax = operating - drivers["interest_m"]
        tax = drivers["tax_rate"] * pre_tax if pre_tax > 0 else 0.0
        out[base_year + 1 + k] = dict(zip(COLUMNS, [revenue, gross, ebitda, operating, pre_tax, tax, pre_tax - tax]))
    return out


def table_of(s, *args, what):
    table = s.call("forecast_income", *args)
    expect.true(isinstance(table, pd.DataFrame), f"`{what}` should return a DataFrame; it returned {short(table)}.")
    expect.true(list(table.columns) == COLUMNS, f"`{what}` should have the columns {COLUMNS}; it has {list(table.columns)}.")
    expect.true(table.index.name == "fiscal_year", f"The index of `{what}` should be named `fiscal_year`; it is {table.index.name!r}.")
    return table


def compare(table, expected, what, columns=COLUMNS):
    years = [int(y) for y in table.index]
    expect.true(years == sorted(expected), f"`{what}` should be indexed by the forecast years {sorted(expected)}; it has {years}.")
    for year, row in expected.items():
        for c in columns:
            expect.close(float(table.loc[year, c]), row[c], tol=1e-9, rel=1e-9, what=f"{what}.loc[{year}, {c!r}]")


@check("Revenue compounds year on year", concept="fin.growth_rates",
       feedback="Each year's revenue is the previous year's times one plus that year's growth: the growth factors "
       "multiply. Adding the growth rates, or growing every year from the base, gives a different path.")
def revenue(s):
    table = table_of(s, 1203.22, [0.06, 0.05, 0.04], DRIVERS, 2025, what="forecast_income(1203.22, [0.06, 0.05, 0.04], drivers, 2025)")
    compare(table, reference(1203.22, [0.06, 0.05, 0.04], DRIVERS, 2025), "forecast", columns=["revenue_m"])


@check("Every line follows from revenue and the drivers", concept="fin.driver_forecasting",
       feedback="Gross profit is revenue x gross margin; EBITDA subtracts revenue x the opex ratio; operating profit "
       "subtracts revenue x the D&A ratio; pre-tax income subtracts the interest; tax is the rate times a positive "
       "pre-tax income.")
def lines(s):
    table = table_of(s, 1203.22, [0.06, 0.05, 0.04], DRIVERS, 2025, what="forecast_income(...)")
    compare(table, reference(1203.22, [0.06, 0.05, 0.04], DRIVERS, 2025), "forecast")


@check("Margins come out as the drivers say", concept="fin.margins",
       feedback="Gross profit over revenue must equal `gross_margin` in every year, and EBITDA over revenue must "
       "equal gross margin minus the opex ratio. If they drift, a line is computed on the wrong base.")
def margins(s):
    table = table_of(s, 500.0, [0.10, -0.05, 0.0, 0.08], DRIVERS, 2025, what="forecast_income(500.0, ...)")
    expect.true(bool(np.allclose(table["gross_profit_m"] / table["revenue_m"], 0.42, rtol=0, atol=1e-12)),
                "gross_profit_m / revenue_m should be 0.42 in every year.")
    expect.true(bool(np.allclose(table["ebitda_m"] / table["revenue_m"], 0.13, rtol=0, atol=1e-12)),
                "ebitda_m / revenue_m should be 0.42 - 0.29 = 0.13 in every year.")


@check("No tax on a loss", category="edge", concept="fin.driver_forecasting",
       feedback="When pre-tax income is negative the tax expense is zero, so net income equals pre-tax income. A "
       "negative tax would invent a refund the company may never receive.")
def losses(s):
    drivers = {"gross_margin": 0.30, "opex_ratio": 0.28, "da_ratio": 0.03, "interest_m": 2.0, "tax_rate": 0.25}
    table = table_of(s, 100.0, [0.20, 0.20, 0.20], drivers, 2025, what="forecast_income(100.0, ..., loss-making drivers)")
    compare(table, reference(100.0, [0.20, 0.20, 0.20], drivers, 2025), "forecast")
    expect.true(bool((table["tax_expense_m"] >= 0).all()), "Tax should never be negative.")


@check("Any number of years, from any base year", category="edge", concept="py.functions",
       feedback="The forecast has one row per growth rate given, indexed from `base_year + 1`. One year, and a year "
       "of zero growth, must both work.")
def lengths(s):
    one = table_of(s, 80.0, [0.0], DRIVERS, 2030, what="forecast_income(80.0, [0.0], drivers, 2030)")
    compare(one, reference(80.0, [0.0], DRIVERS, 2030), "forecast")
    arr = table_of(s, 80.0, np.array([0.03] * 7), DRIVERS, 2025, what="forecast_income(80.0, np.array([0.03] * 7), drivers, 2025)")
    compare(arr, reference(80.0, [0.03] * 7, DRIVERS, 2025), "forecast")


@check("Arrays, not a loop over the years", category="efficiency", concept="ds.numpy_vectorisation",
       feedback="Compounding over all the years is one call: `np.cumprod(1 + growth)`. Each later line is array "
       "arithmetic on the whole revenue array, with `np.where` for the tax rule.")
def vectorised(s):
    expect.true(not s.uses_loop(within="forecast_income") and not s.uses_comprehension(within="forecast_income"),
                "`forecast_income` loops over the years. Use NumPy arrays for the whole forecast at once.")


@check("The drivers are not changed", category="quality", concept="py.functions",
       feedback="Read the drivers; do not add keys to the dict or change the growth list you were given.")
def no_mutation(s):
    s.expect_no_mutation("forecast_income", 1203.22, [0.06, 0.05, 0.04], dict(DRIVERS), 2025)
