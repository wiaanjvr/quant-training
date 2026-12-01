import csv
import math

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short

INCOME_MONEY = ["revenue_m", "cost_of_sales_m", "gross_profit_m", "operating_expenses_m", "other_operating_income_m",
                "ebitda_m", "depreciation_amortisation_m", "impairment_m", "operating_profit_m", "interest_expense_m",
                "pre_tax_income_m", "tax_expense_m", "net_income_m"]
BALANCE_MONEY = ["cash_m", "receivables_m", "inventory_m", "other_current_assets_m", "total_current_assets_m",
                 "property_plant_equipment_m", "intangible_assets_m", "other_non_current_assets_m", "total_assets_m",
                 "payables_m", "short_term_debt_m", "other_current_liabilities_m", "total_current_liabilities_m",
                 "long_term_debt_m", "other_non_current_liabilities_m", "total_liabilities_m", "share_capital_m",
                 "retained_earnings_m", "total_equity_m", "total_liabilities_and_equity_m"]


def reference(name, money, base):
    """{(ticker, year): {column: value}} from the csv module."""
    out = {}
    with open(name, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            b = float(row[base])
            out[(row["ticker"], int(row["fiscal_year"]))] = {c: (float(row[c]) / b if b > 0 else math.nan) for c in money}
    return out


def table_of(s, statement, base, what):
    table = s.call("common_size", statement, base)
    expect.true(isinstance(table, pd.DataFrame),
                f"`{what}` should return a DataFrame, but it returned {short(table)} ({type(table).__name__}).")
    expect.true(list(table.index.names) == ["ticker", "fiscal_year"],
                f"`{what}` should be indexed by `ticker` and `fiscal_year`; its index names are {list(table.index.names)}. "
                "`set_index([\"ticker\", \"fiscal_year\"])` gives both levels.")
    return table


def compare(table, expected, columns, what):
    keys = sorted(expected)
    expect.true(list(table.index) == keys,
                f"`{what}` should have one row per company and year, sorted by ticker then year; its first rows are {short(list(table.index)[:4])}.")
    got = table[columns].to_numpy(dtype=float)
    want = np.array([[expected[k][c] for c in columns] for k in keys], dtype=float)
    bad = ~((np.isnan(got) & np.isnan(want)) | np.isclose(got, want, rtol=1e-9, atol=1e-12))
    if bad.any():
        r, c = map(int, np.argwhere(bad)[0])
        raise CheckFailed(f"`{what}.loc[{keys[r]!r}, {columns[c]!r}]` should be {float(want[r, c])!r}, but it is {float(got[r, c])!r}.")


@check("The income statement in common size: index and money columns", concept="fin.common_size",
       feedback="Index by `ticker` and `fiscal_year`, sorted, and keep every column ending in `_m` in the "
       "statement's order, except the share counts.")
def income_shape(s):
    table = table_of(s, pd.read_csv("income_statement.csv"), "revenue_m", "common_size(income, 'revenue_m')")
    expect.true(list(table.columns) == INCOME_MONEY,
                f"The columns should be the income statement's money columns in order: {INCOME_MONEY}. They are {list(table.columns)}.")


@check("Share counts are not money", category="edge", concept="fin.common_size",
       feedback="`shares_weighted_m` and `shares_year_end_m` are in millions of shares. Divided by revenue or by "
       "total assets they mean nothing, so they do not belong in a common-size statement.")
def no_share_counts(s):
    for name, base in [("income_statement.csv", "revenue_m"), ("balance_sheet.csv", "total_assets_m")]:
        table = table_of(s, pd.read_csv(name), base, f"common_size(pd.read_csv({name!r}), {base!r})")
        cols = list(table.columns)
        expect.true("shares_weighted_m" not in cols and "shares_year_end_m" not in cols,
                    f"`common_size` on {name} kept a share count among its columns: {cols}.")


@check("Every line divided by revenue, row by row", concept="fin.margins",
       feedback="Each value is that line over the same company's revenue in the same year: gross profit over "
       "revenue is the gross margin, net income over revenue the net margin.")
def income_values(s):
    table = table_of(s, pd.read_csv("income_statement.csv"), "revenue_m", "common")
    compare(table, reference("income_statement.csv", INCOME_MONEY, "revenue_m"), INCOME_MONEY, "common")


@check("The balance sheet over total assets, including the FY2020 opening balance", concept="fin.common_size",
       feedback="The same function must work for any statement: on the balance sheet the base is total assets, "
       "and its money columns run from cash to total liabilities and equity.")
def balance_values(s):
    table = table_of(s, pd.read_csv("balance_sheet.csv"), "total_assets_m", "common_size(balance, 'total_assets_m')")
    expect.true(list(table.columns) == BALANCE_MONEY,
                f"The columns should be the balance sheet's money columns in order: {BALANCE_MONEY}. They are {list(table.columns)}.")
    compare(table, reference("balance_sheet.csv", BALANCE_MONEY, "total_assets_m"), BALANCE_MONEY, "assets")


@check("A zero or negative base gives a row of NaN, in any input order", category="edge", concept="fin.common_size",
       feedback="Divide only where the base is positive; elsewhere every value is undefined, not infinite. "
       "Sort the index so that the output does not depend on the order of the rows given.")
def bad_base(s):
    statement = pd.DataFrame({"ticker": ["BBB", "AAA", "AAA", "BBB"], "fiscal_year": [2025, 2025, 2024, 2024],
                              "currency": "USD", "revenue_m": [0.0, 200.0, 100.0, -5.0],
                              "operating_profit_m": [3.0, 30.0, 12.0, 1.0], "shares_weighted_m": [9.0, 9.0, 9.0, 9.0]})
    table = table_of(s, statement, "revenue_m", "common_size(small, 'revenue_m')")
    expect.true(list(table.index) == [("AAA", 2024), ("AAA", 2025), ("BBB", 2024), ("BBB", 2025)],
                f"The index should be sorted: [('AAA', 2024), ('AAA', 2025), ('BBB', 2024), ('BBB', 2025)]; it is {list(table.index)}.")
    expect.true(list(table.columns) == ["revenue_m", "operating_profit_m"],
                f"The columns should be ['revenue_m', 'operating_profit_m']; they are {list(table.columns)}.")
    values = table.to_numpy(dtype=float)
    expect.true(not np.isinf(values).any(), "No value may be infinite: a zero base makes the row undefined.")
    expect.true(np.isnan(values[2:]).all(), "BBB's revenue is zero in one year and negative in the other: both rows should be NaN.")
    expect.close(float(table.loc[("AAA", 2025), "operating_profit_m"]), 0.15, tol=1e-12, what="common.loc[('AAA', 2025), 'operating_profit_m']")


@check("yearly_change: each company's change from its own previous year", concept="ds.pandas_groupby",
       feedback="Group by the ticker level and take `diff()`, so that each year is compared with the same company's "
       "previous year and never with the row above it.")
def change_values(s):
    common = pd.DataFrame(reference("balance_sheet.csv", BALANCE_MONEY, "total_assets_m")).T
    common.index = common.index.set_names(["ticker", "fiscal_year"])
    common = common.sort_index()
    result = s.call("yearly_change", common, "inventory_m")
    expect.true(isinstance(result, pd.Series), f"`yearly_change(assets, 'inventory_m')` should return a Series; it returned {short(result)}.")
    expect.true(result.name == "inventory_m", f"The Series should be named 'inventory_m'; it is named {result.name!r}.")
    expect.true(list(result.index) == list(common.index), "The Series should have the same index as the table it was given.")
    for key in [("TMH", 2025), ("TMH", 2021), ("ABE", 2023)]:
        want = common.loc[key, "inventory_m"] - common.loc[(key[0], key[1] - 1), "inventory_m"]
        expect.close(float(result.loc[key]), float(want), tol=1e-12, what=f"yearly_change(assets, 'inventory_m').loc[{key!r}]")


@check("yearly_change: every company's first year is NaN", category="edge", concept="ds.pandas_groupby",
       feedback="A company's first year has no previous year of its own. A plain `diff()` down the whole column "
       "subtracts the previous company's last year instead.")
def first_years(s):
    common = pd.DataFrame(reference("income_statement.csv", INCOME_MONEY, "revenue_m")).T
    common.index = common.index.set_names(["ticker", "fiscal_year"])
    common = common.sort_index()
    result = s.call("yearly_change", common, "operating_profit_m")
    firsts = result.xs(2021, level="fiscal_year")
    expect.true(bool(firsts.isna().all()), f"Every company's FY2021 change should be NaN; {int(firsts.notna().sum())} of them are not.")
    expect.true(int(result.isna().sum()) == 60, f"Exactly 60 values (one first year per company) should be NaN; {int(result.isna().sum())} are.")


@check("The inputs are not changed", category="quality", concept="fin.common_size",
       feedback="Build a new table. `set_index(..., inplace=True)` or adding a column changes the caller's DataFrame.")
def no_mutation(s):
    s.expect_no_mutation("common_size", pd.read_csv("income_statement.csv"), "revenue_m")
